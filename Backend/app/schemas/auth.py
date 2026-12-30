from pydantic import BaseModel, ConfigDict, EmailStr
from datetime import datetime


class RegisterRequest(BaseModel):
    name: str
    phone: str
    email: EmailStr
    password: str


class CompleteProfileRequest(BaseModel):
    phone: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ApplySellerRequest(BaseModel):
    shop_name: str
    campus: str
    student_id: str


class UserResponse(BaseModel):
    id: str
    name: str
    phone: str
    phone_pending: bool = False
    email: EmailStr
    role: str
    seller_status: str | None
    shop_name: str | None
    campus: str | None
    student_id: str | None
    id_document_url: str | None
    created_at: datetime | None
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class UserWithWalletResponse(UserResponse):
    wallet_id: str | None
    balance: float | None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserWithWalletResponse
