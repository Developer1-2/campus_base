from pydantic import BaseModel, ConfigDict, Field


class OrderItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(gt=0)


class OrderCheckoutRequest(BaseModel):
    items: list[OrderItemRequest]


class OrderItemResponse(BaseModel):
    id: str
    product_id: str
    product_title: str | None = None
    seller_id: str
    quantity: int
    price: float
    commission: float
    seller_payout: float

    model_config = ConfigDict(from_attributes=True)


class OrderResponse(BaseModel):
    id: str
    subtotal: float
    commission: float
    total: float
    status: str
    created_at: str
    items: list[OrderItemResponse]

    model_config = ConfigDict(from_attributes=True)


class OrderListResponse(BaseModel):
    orders: list[OrderResponse]
