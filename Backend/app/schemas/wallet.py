from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class WalletTransactionResponse(BaseModel):
    id: str
    type: str
    amount: float
    description: str | None
    eversend_reference: str | None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WalletResponse(BaseModel):
    wallet_id: str
    balance: float
    transactions: list[WalletTransactionResponse]


class WalletTopupRequest(BaseModel):
    amount: float = Field(gt=0)
    provider: Literal["MTN", "AIRTEL"]


class WalletTopupResponse(BaseModel):
    eversend_reference: str
    payment_link_or_prompt: str
    status: str


class WalletWithdrawRequest(BaseModel):
    amount: float = Field(gt=0)
    provider: Literal["MTN", "AIRTEL"]
    phone_number: str


class WalletWithdrawResponse(BaseModel):
    eversend_reference: str
    status: str
