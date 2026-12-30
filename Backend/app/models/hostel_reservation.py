import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, DECIMAL, Enum, ForeignKey, String
from sqlalchemy.orm import relationship

from models.base import Base


class HostelReservationStatus(str, enum.Enum):
    confirmed = "confirmed"
    completed = "completed"
    cancelled = "cancelled"


class HostelReservation(Base):
    __tablename__ = "hostel_reservations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    hostel_id = Column(String(36), ForeignKey("hostels.id"), nullable=False)
    student_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    reservation_fee = Column(DECIMAL(12, 2), nullable=False)
    status = Column(
        Enum(HostelReservationStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        default=HostelReservationStatus.confirmed,
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    hostel = relationship("Hostel", back_populates="reservations")
    student = relationship("User", back_populates="reservations")
