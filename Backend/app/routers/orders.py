from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from core.dependencies import get_current_user, get_db
from schemas.order import OrderCheckoutRequest, OrderListResponse, OrderResponse, OrderItemResponse
from services.order_service import checkout_order, get_buyer_order, get_buyer_orders, get_seller_orders

router = APIRouter()


@router.post("/checkout", response_model=OrderResponse)
def checkout(payload: OrderCheckoutRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    try:
        order, _, wallet = checkout_order(db, user, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    return OrderResponse(
        id=order.id,
        subtotal=float(order.subtotal),
        commission=float(order.commission),
        total=float(order.total),
        status=order.status,
        created_at=order.created_at.isoformat(),
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                seller_id=item.seller_id,
                quantity=item.quantity,
                price=float(item.price),
                commission=float(item.commission),
                seller_payout=float(item.seller_payout),
            )
            for item in order.items
        ],
    )


@router.get("/mine", response_model=OrderListResponse)
def list_mine(db: Session = Depends(get_db), user=Depends(get_current_user)):
    orders = get_buyer_orders(db, user)
    return OrderListResponse(
        orders=[
            OrderResponse(
                id=order.id,
                subtotal=float(order.subtotal),
                commission=float(order.commission),
                total=float(order.total),
                status=order.status,
                created_at=order.created_at.isoformat(),
                items=[
                    OrderItemResponse(
                        id=item.id,
                        product_id=item.product_id,
                        seller_id=item.seller_id,
                        quantity=item.quantity,
                        price=float(item.price),
                        commission=float(item.commission),
                        seller_payout=float(item.seller_payout),
                    )
                    for item in order.items
                ],
            )
            for order in orders
        ]
    )


@router.get("/seller", response_model=OrderListResponse)
def list_seller_orders(db: Session = Depends(get_db), user=Depends(get_current_user)):
    # Return orders that include items for the current seller; items are filtered to the seller
    orders = get_seller_orders(db, user)
    result = []
    for order in orders:
        # filter items to only those that belong to this seller
        items = [
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                seller_id=item.seller_id,
                quantity=item.quantity,
                price=float(item.price),
                commission=float(item.commission),
                seller_payout=float(item.seller_payout),
            )
            for item in order.items
            if item.seller_id == user.id
        ]
        result.append(
            OrderResponse(
                id=order.id,
                subtotal=float(order.subtotal),
                commission=float(order.commission),
                total=float(order.total),
                status=order.status,
                created_at=order.created_at.isoformat(),
                items=items,
            )
        )
    return OrderListResponse(orders=result)


@router.get("/{order_id}", response_model=OrderResponse)
def retrieve_order(order_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    order = get_buyer_order(db, user, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return OrderResponse(
        id=order.id,
        subtotal=float(order.subtotal),
        commission=float(order.commission),
        total=float(order.total),
        status=order.status,
        created_at=order.created_at.isoformat(),
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                product_title=item.product.title if item.product else None,
                seller_id=item.seller_id,
                quantity=item.quantity,
                price=float(item.price),
                commission=float(item.commission),
                seller_payout=float(item.seller_payout),
            )
            for item in order.items
        ],
    )
