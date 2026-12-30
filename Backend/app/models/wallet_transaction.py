import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import relationship

from models.base import Base
from models.wallet import WalletType


class TransactionStatus(str, enum.Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    wallet_id = Column(String(36), ForeignKey("wallets.id"), nullable=False)
    type = Column(Enum(WalletType, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    description = Column(String(255), nullable=True)
    eversend_reference = Column(String(100), nullable=True)
    status = Column(Enum(TransactionStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False, default=TransactionStatus.completed)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    wallet = relationship("Wallet", back_populates="transactions")
