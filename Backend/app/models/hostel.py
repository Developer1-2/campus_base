import uuid
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, DECIMAL, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from models.base import Base


class Hostel(Base):
    __tablename__ = "hostels"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(150), nullable=False)
    location = Column(String(255), nullable=True)
    distance_km = Column(DECIMAL(5, 2), nullable=True)
    rent_per_semester = Column(DECIMAL(12, 2), nullable=False)
    description = Column(Text, nullable=True)
    amenities = Column(JSON, nullable=True)
    image_urls = Column(JSON, nullable=True)
    video_url = Column(String(255), nullable=True)
    total_rooms = Column(Integer, nullable=True)
    available_rooms = Column(Integer, nullable=True, default=0)
    contact_phone = Column(String(30), nullable=True)
    surveyed = Column(Boolean, nullable=False, default=False)
    listed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    reservations = relationship("HostelReservation", back_populates="hostel")
