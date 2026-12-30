from typing import Literal

from pydantic import BaseModel, ConfigDict


class SellerSummary(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    student_id: str | None
    id_document_url: str | None
    shop_name: str | None
    campus: str | None
    seller_status: str | None

    model_config = ConfigDict(from_attributes=True)


class SellerDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]


class AdminUserSummary(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    role: str
    seller_status: str | None
    shop_name: str | None
    campus: str | None
    wallet_balance: float | None
    created_at: str

    model_config = ConfigDict(from_attributes=True)


class AdminReservationSummary(BaseModel):
    id: str
    student_name: str | None
    student_phone: str | None
    hostel_name: str | None
    reservation_date: str | None
    status: str

    model_config = ConfigDict(from_attributes=True)


class AdminOverviewResponse(BaseModel):
    pending_sellers: int
    listed_hostels: int
    active_users: int
    commission_this_month: float
