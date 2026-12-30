from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.order import Order
from models.order_item import OrderItem
from models.user import SellerStatus, User
from models.hostel import Hostel
from models.hostel_reservation import HostelReservation


def list_pending_sellers(db: Session) -> list[User]:
    return db.execute(select(User).where(User.seller_status == SellerStatus.pending)).scalars().all()


def set_seller_decision(db: Session, seller_id: str, decision: str) -> User:
    seller = db.get(User, seller_id)
    if not seller:
        raise ValueError("Seller not found")
    if decision not in {SellerStatus.approved.value, SellerStatus.rejected.value}:
        raise ValueError("Decision must be approved or rejected")
    seller.seller_status = SellerStatus(decision)
    db.add(seller)
    db.commit()
    db.refresh(seller)
    return seller


def admin_overview(db: Session) -> dict[str, int | float]:
    now = datetime.utcnow()
    first_day = datetime(now.year, now.month, 1)
    pending_sellers = db.execute(select(func.count()).select_from(User).where(User.seller_status == SellerStatus.pending)).scalar_one()
    listed_hostels = db.execute(select(func.count()).select_from(Hostel).where(Hostel.listed.is_(True))).scalar_one()
    active_users = db.execute(select(func.count()).select_from(User)).scalar_one()

    marketplace_commission = db.execute(
        select(func.coalesce(func.sum(OrderItem.commission), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.created_at >= first_day)
    ).scalar_one()

    reservation_fees = db.execute(
        select(func.coalesce(func.sum(HostelReservation.reservation_fee), 0))
        .where(HostelReservation.created_at >= first_day)
    ).scalar_one()

    commission_this_month = (marketplace_commission or 0) + (reservation_fees or 0)

    return {
        "pending_sellers": int(pending_sellers),
        "listed_hostels": int(listed_hostels),
        "active_users": int(active_users),
        "commission_this_month": float(commission_this_month),
    }
