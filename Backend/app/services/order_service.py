from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.order import Order
from models.order_item import OrderItem
from models.product import Product, ProductStatus
from models.user import User
from models.wallet import Wallet
from models.wallet_transaction import TransactionStatus, WalletTransaction, WalletType
from schemas.order import OrderCheckoutRequest

COMMISSION_RATE = Decimal("0.02")


def checkout_order(db: Session, buyer: User, payload: OrderCheckoutRequest) -> tuple[Order, list[OrderItem], Wallet]:
    if not payload.items:
        raise ValueError("No items supplied for checkout")

    try:
        wallet = db.query(Wallet).filter(Wallet.user_id == buyer.id).with_for_update().one()
        order = Order(subtotal=Decimal("0"), commission=Decimal("0"), total=Decimal("0"), status="paid", buyer_id=buyer.id)
        db.add(order)
        db.flush()

        subtotal = Decimal("0")
        commission_total = Decimal("0")
        seller_payouts = {}
        for item in payload.items:
            product = db.query(Product).filter(Product.id == item.product_id).with_for_update().one_or_none()
            if product is None:
                raise ValueError(f"Product {item.product_id} not found")
            if product.quantity < item.quantity:
                raise ValueError(f"Insufficient stock for product {product.title}")
            line_total = product.price * item.quantity
            line_commission = (line_total * COMMISSION_RATE).quantize(Decimal("0.01"))
            seller_payout_amount = (line_total - line_commission).quantize(Decimal("0.01"))
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                seller_id=product.seller_id,
                quantity=item.quantity,
                price=product.price,
                commission=line_commission,
                seller_payout=seller_payout_amount,
            )
            db.add(order_item)
            product.quantity -= item.quantity
            if product.quantity <= 0:
                product.status = ProductStatus.sold_out
            subtotal += line_total
            commission_total += line_commission
            seller_payout = seller_payouts.setdefault(product.seller_id, {"amount": Decimal("0"), "titles": []})
            seller_payout["amount"] += seller_payout_amount
            seller_payout["titles"].append(product.title)

        order.subtotal = subtotal.quantize(Decimal("0.01"))
        order.commission = commission_total.quantize(Decimal("0.01"))
        order.total = order.subtotal

        if wallet.balance < order.total:
            raise ValueError("Insufficient wallet balance")
        wallet.balance = wallet.balance - order.total

        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type=WalletType.purchase,
            amount=-order.total,
            description="Order checkout",
            status=TransactionStatus.completed,
        )
        db.add(transaction)
        for seller_id, seller_payout in seller_payouts.items():
            seller_wallet = db.query(Wallet).filter(Wallet.user_id == seller_id).with_for_update().one()
            seller_wallet.balance = seller_wallet.balance + seller_payout["amount"]
            db.add(WalletTransaction(
                wallet_id=seller_wallet.id,
                type=WalletType.sale,
                amount=seller_payout["amount"],
                description=f"Sale — {', '.join(seller_payout['titles'])} (2% commission deducted)",
                status=TransactionStatus.completed,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(order)
    db.refresh(wallet)
    return order, order.items, wallet


def get_buyer_orders(db: Session, buyer: User) -> list[Order]:
    return db.execute(select(Order).where(Order.buyer_id == buyer.id).order_by(Order.created_at.desc())).scalars().all()


def get_buyer_order(db: Session, buyer: User, order_id: str) -> Order | None:
    return db.execute(
        select(Order).where(Order.id == order_id, Order.buyer_id == buyer.id)
    ).scalar_one_or_none()


def get_seller_orders(db: Session, seller: User) -> list[Order]:
    # Find order ids that contain items sold by this seller
    order_ids = db.execute(select(OrderItem.order_id).where(OrderItem.seller_id == seller.id)).scalars().all()
    if not order_ids:
        return []
    # Query orders by those ids, most recent first
    return db.execute(select(Order).where(Order.id.in_(set(order_ids))).order_by(Order.created_at.desc())).scalars().all()
