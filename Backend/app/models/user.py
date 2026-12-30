import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Enum, String, Text
from sqlalchemy.orm import relationship

from models.base import Base


class UserRole(str, enum.Enum):
    buyer = "buyer"
    seller = "seller"
    admin = "admin"


class SellerStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(120), nullable=False)
    phone = Column(String(20), unique=True, nullable=False)
    phone_pending = Column(Boolean, nullable=False, default=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False, default=UserRole.buyer)
    seller_status = Column(Enum(SellerStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=True)
    shop_name = Column(String(120), nullable=True)
    campus = Column(String(120), nullable=True)
    student_id = Column(String(60), nullable=True)
    id_document_url = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    wallet = relationship("Wallet", uselist=False, back_populates="user")
    products = relationship("Product", back_populates="seller")
    orders = relationship("Order", back_populates="buyer")
    reservations = relationship("HostelReservation", back_populates="student")
