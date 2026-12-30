from sqlalchemy.orm import Session

from core.security import get_password_hash, verify_password
from models.user import SellerStatus, User, UserRole
from models.wallet import Wallet
from schemas.auth import RegisterRequest


def register_user(db: Session, payload: RegisterRequest) -> User:
    user = User(
        name=payload.name,
        phone=payload.phone,
        email=payload.email,
        password_hash=get_password_hash(payload.password),
        role=UserRole.buyer,
    )
    db.add(user)
    db.flush()
    wallet = Wallet(user_id=user.id, balance=0)
    db.add(wallet)
    db.commit()
    db.refresh(user)
    return user


def register_seller(
    db: Session,
    name: str,
    phone: str,
    email: str,
    password: str,
    shop_name: str,
    campus: str,
    category: str | None,
    bio: str | None,
    student_id: str,
    id_document_url: str,
) -> User:
    user = User(
        name=name,
        phone=phone,
        email=email,
        password_hash=get_password_hash(password),
        role=UserRole.seller,
        seller_status=SellerStatus.pending,
        shop_name=shop_name,
        campus=campus,
        student_id=student_id,
        id_document_url=id_document_url,
    )
    db.add(user)
    db.flush()
    wallet = Wallet(user_id=user.id, balance=0)
    db.add(wallet)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = db.query(User).filter(User.email == email).one_or_none()
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


def apply_seller(db: Session, user: User, shop_name: str, campus: str, student_id: str, id_document_url: str) -> User:
    user.role = UserRole.seller
    user.shop_name = shop_name
    user.campus = campus
    user.student_id = student_id
    user.id_document_url = id_document_url
    user.seller_status = SellerStatus.pending
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
