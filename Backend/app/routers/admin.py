from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
import asyncio

from core.dependencies import get_db, require_role
from schemas.admin import AdminOverviewResponse, AdminUserSummary, SellerDecisionRequest, SellerSummary
from services.admin_service import admin_overview, list_pending_sellers, set_seller_decision
from services.email_service import send_seller_approval_email, send_seller_rejection_email
from fastapi import Body
from core.config import settings
from services.auth_service import get_password_hash
from core.security import create_access_token
from schemas.auth import TokenResponse
from services.wallet_service import get_user_wallet
from models.hostel import Hostel
from models.hostel_reservation import HostelReservation, HostelReservationStatus
from models.user import User, UserRole
from sqlalchemy.orm import Session

router = APIRouter()


@router.post('/login', response_model=TokenResponse)
def admin_login(payload: dict = Body(...), db: Session = Depends(get_db)):
    email = payload.get('email')
    password = payload.get('password')
    # If admin credentials are not configured, reject
    if not settings.admin_email or not settings.admin_password:
        raise HTTPException(status_code=401, detail='Admin login not configured')
    if email != settings.admin_email or password != settings.admin_password:
        raise HTTPException(status_code=401, detail='Invalid admin credentials')

    # find or create admin user in DB so existing auth/role checks work
    user = db.query(User).filter(User.email == settings.admin_email).one_or_none()
    if not user:
        # create a minimal admin user
        user = User(
            name=settings.admin_name or 'Administrator',
            phone=settings.admin_phone or '0000000000',
            email=settings.admin_email,
            password_hash=get_password_hash(settings.admin_password),
            role=UserRole.admin,
        )
        db.add(user)
        db.flush()
        # create wallet row if needed
        from models.wallet import Wallet
        wallet = Wallet(user_id=user.id, balance=0)
        db.add(wallet)
        db.commit()
        db.refresh(user)
    # issue token for admin user
    token = create_access_token(subject=user.id)
    wallet = get_user_wallet(db, user)
    return TokenResponse(access_token=token, user={
        'id': user.id,
        'name': user.name,
        'phone': user.phone,
        'email': user.email,
        'role': user.role.value if hasattr(user.role, 'value') else user.role,
        'seller_status': user.seller_status.value if hasattr(user.seller_status, 'value') else user.seller_status,
        'shop_name': user.shop_name,
        'campus': user.campus,
        'student_id': user.student_id,
        'id_document_url': user.id_document_url,
        'created_at': user.created_at,
        'updated_at': user.updated_at,
        'wallet_id': wallet.id if wallet else None,
        'balance': float(wallet.balance) if wallet else None,
    })


@router.get("/sellers/pending", response_model=list[SellerSummary])
def pending_sellers(db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    sellers = list_pending_sellers(db)
    return [
        SellerSummary(
            id=seller.id,
            name=seller.name,
            email=seller.email,
            phone=seller.phone,
            student_id=seller.student_id,
            id_document_url=seller.id_document_url,
            shop_name=seller.shop_name,
            campus=seller.campus,
            seller_status=seller.seller_status.value if hasattr(seller.seller_status, "value") else seller.seller_status,
        )
        for seller in sellers
    ]


@router.patch("/sellers/{seller_id}/decision")
async def seller_decision(seller_id: str, payload: SellerDecisionRequest, db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    try:
        seller = set_seller_decision(db, seller_id, payload.decision)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    
    # Send email asynchronously after database commit
    # Don't block the response if email fails
    async def send_email_async():
        try:
            if payload.decision == 'approved':
                await send_seller_approval_email(seller.email, seller.name)
            elif payload.decision == 'rejected':
                await send_seller_rejection_email(seller.email, seller.name)
        except Exception as e:
            # Email failure is logged but doesn't affect the response
            pass
    
    # Fire and forget: schedule email sending without waiting
    try:
        asyncio.create_task(send_email_async())
    except RuntimeError:
        # If not in async context, try to run it synchronously
        # This shouldn't happen in normal FastAPI usage, but handle it gracefully
        pass
    
    return {"message": "Seller decision recorded"}


@router.get("/users", response_model=list[AdminUserSummary])
def list_users(q: str | None = Query(default=None), db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    query = db.query(User)
    if q:
        term = f"%{q.lower()}%"
        query = query.filter(
            (User.name.ilike(term)) |
            (User.email.ilike(term)) |
            (User.phone.ilike(term)) |
            (User.shop_name.ilike(term)) |
            (User.campus.ilike(term))
        )

    users = query.order_by(User.created_at.desc()).all()
    return [
        AdminUserSummary(
            id=user.id,
            name=user.name,
            email=user.email,
            phone=user.phone,
            role=user.role.value if hasattr(user.role, "value") else str(user.role),
            seller_status=user.seller_status.value if hasattr(user.seller_status, "value") and user.seller_status is not None else None,
            shop_name=user.shop_name,
            campus=user.campus,
            wallet_balance=float(user.wallet.balance) if user.wallet and user.wallet.balance is not None else None,
            created_at=user.created_at.isoformat() if user.created_at else None,
        )
        for user in users
    ]


@router.get("/reservations", response_model=list[dict])
def list_reservations(db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    reservations = (
        db.query(HostelReservation)
        .join(User, HostelReservation.student_id == User.id)
        .join(Hostel, HostelReservation.hostel_id == Hostel.id)
        .order_by(HostelReservation.created_at.desc())
        .all()
    )
    return [
        {
            "id": reservation.id,
            "student_name": reservation.student.name if reservation.student else None,
            "student_phone": reservation.student.phone if reservation.student else None,
            "hostel_name": reservation.hostel.name if reservation.hostel else None,
            "reservation_date": reservation.created_at.isoformat() if reservation.created_at else None,
            "status": reservation.status.value if hasattr(reservation.status, "value") else str(reservation.status),
        }
        for reservation in reservations
    ]


@router.patch("/reservations/{reservation_id}/complete")
def complete_reservation(reservation_id: str, db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    reservation = db.query(HostelReservation).filter(HostelReservation.id == reservation_id).one_or_none()
    if not reservation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    if reservation.status in {HostelReservationStatus.completed, HostelReservationStatus.cancelled}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This reservation is already final")
    reservation.status = HostelReservationStatus.completed
    db.commit()
    return {"message": "Reservation marked as completed", "status": reservation.status.value}


@router.patch("/reservations/{reservation_id}/cancel")
def cancel_reservation(reservation_id: str, db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    reservation = db.query(HostelReservation).filter(HostelReservation.id == reservation_id).one_or_none()
    if not reservation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reservation not found")
    if reservation.status in {HostelReservationStatus.completed, HostelReservationStatus.cancelled}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This reservation is already final")

    hostel = db.query(Hostel).filter(Hostel.id == reservation.hostel_id).with_for_update().one_or_none()
    if hostel is not None:
        hostel.available_rooms = (hostel.available_rooms or 0) + 1
    reservation.status = HostelReservationStatus.cancelled
    db.commit()
    return {"message": "Reservation cancelled and room made available", "status": reservation.status.value}


@router.get("/overview", response_model=AdminOverviewResponse)
def overview(db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    result = admin_overview(db)
    return AdminOverviewResponse(**result)
