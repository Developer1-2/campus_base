from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from models.hostel import Hostel
from models.hostel_reservation import HostelReservation, HostelReservationStatus
from models.user import User, UserRole
from models.wallet import Wallet
from models.wallet_transaction import TransactionStatus, WalletTransaction, WalletType


def resolve_hostel_contact_phone(db: Session, hostel: Hostel) -> str | None:
    if hostel.contact_phone:
        return hostel.contact_phone
    admin = db.query(User).filter(User.role == UserRole.admin).first()
    return admin.phone if admin else None

RESERVATION_FEE = Decimal("40000")


def list_listed_hostels(
    db: Session,
    query: str | None = None,
    max_distance_km: float | None = None,
    min_rent: float | None = None,
    max_rent: float | None = None,
    amenities: list[str] | None = None,
    sort: str | None = None,
) -> list[Hostel]:
    statement = select(Hostel).where(Hostel.listed.is_(True))
    if query:
        search = f"%{query}%"
        statement = statement.where((Hostel.name.ilike(search)) | (Hostel.location.ilike(search)))
    if max_distance_km is not None:
        statement = statement.where(Hostel.distance_km <= max_distance_km)
    if min_rent is not None:
        statement = statement.where(Hostel.rent_per_semester >= min_rent)
    if max_rent is not None:
        statement = statement.where(Hostel.rent_per_semester <= max_rent)
    if sort == "price_asc":
        statement = statement.order_by(Hostel.rent_per_semester.asc())
    elif sort == "price_desc":
        statement = statement.order_by(Hostel.rent_per_semester.desc())
    else:
        statement = statement.order_by(Hostel.distance_km.asc())

    hostels = db.execute(statement).scalars().all()
    if amenities:
        wanted = {item.casefold() for item in amenities}
        hostels = [
            hostel for hostel in hostels
            if wanted.issubset({str(item).casefold() for item in (hostel.amenities or [])})
        ]
    return hostels


def list_all_hostels(db: Session) -> list[Hostel]:
    return db.execute(select(Hostel)).scalars().all()


def get_hostel(db: Session, hostel_id: str) -> Hostel | None:
    return db.get(Hostel, hostel_id)


def create_hostel(db: Session, data: dict) -> Hostel:
    total_rooms = data.get("total_rooms")
    available_rooms = data.get("available_rooms")
    if total_rooms is not None:
        total_rooms = int(total_rooms)
    if available_rooms is None and total_rooms is not None:
        available_rooms = total_rooms
    elif available_rooms is not None:
        available_rooms = int(available_rooms)

    contact_phone = data.get("contact_phone")
    if contact_phone is not None and not str(contact_phone).strip():
        contact_phone = None

    hostel = Hostel(
        name=data["name"],
        location=data.get("location"),
        distance_km=data.get("distance_km"),
        rent_per_semester=data["rent_per_semester"],
        description=data.get("description"),
        amenities=data.get("amenities"),
        image_urls=data.get("image_urls"),
        video_url=data.get("video_url"),
        total_rooms=total_rooms,
        available_rooms=available_rooms,
        contact_phone=contact_phone,
        surveyed=data["surveyed"],
        listed=data["surveyed"],
    )
    db.add(hostel)
    db.commit()
    db.refresh(hostel)
    return hostel


def reserve_hostel(db: Session, hostel: Hostel, student: User) -> tuple[HostelReservation, Wallet]:
    if not hostel.listed:
        raise ValueError("Hostel is not listed")

    if hostel.available_rooms is None:
        if hostel.total_rooms is not None:
            hostel.available_rooms = hostel.total_rooms
        else:
            hostel.available_rooms = 0

    if hostel.available_rooms <= 0:
        raise ValueError("This hostel is fully booked")

    try:
        existing_reservation = db.query(HostelReservation).filter(
            HostelReservation.student_id == student.id,
            HostelReservation.hostel_id == hostel.id,
            HostelReservation.status == HostelReservationStatus.confirmed,
        ).first()
        if existing_reservation:
            raise ValueError("You already have a confirmed reservation for this hostel")

        wallet = db.query(Wallet).filter(Wallet.user_id == student.id).with_for_update().one()
        if wallet.balance < RESERVATION_FEE:
            raise ValueError("Insufficient wallet balance")

        wallet.balance = wallet.balance - RESERVATION_FEE
        hostel.available_rooms = hostel.available_rooms - 1

        reservation = HostelReservation(
            hostel_id=hostel.id,
            student_id=student.id,
            reservation_fee=RESERVATION_FEE,
            status=HostelReservationStatus.confirmed,
        )
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type=WalletType.reservation_fee,
            amount=-RESERVATION_FEE,
            description=f"Hostel reservation fee for {hostel.name}",
            status=TransactionStatus.completed,
        )
        db.add(reservation)
        db.add(transaction)
        db.add(wallet)

        admin = db.query(User).filter(User.role == UserRole.admin).first()
        if not admin:
            raise ValueError("Admin account not found")
        admin_wallet = db.query(Wallet).filter(Wallet.user_id == admin.id).with_for_update().one()
        admin_wallet.balance = admin_wallet.balance + RESERVATION_FEE
        admin_transaction = WalletTransaction(
            wallet_id=admin_wallet.id,
            type=WalletType.reservation_fee,
            amount=RESERVATION_FEE,
            description=f"Reservation income for {hostel.name} from {student.name} ({student.id})",
            status=TransactionStatus.completed,
        )
        db.add(admin_wallet)
        db.add(admin_transaction)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(wallet)
    db.refresh(hostel)
    return reservation, wallet
