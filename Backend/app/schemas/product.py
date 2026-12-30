from pydantic import BaseModel, ConfigDict, Field


class SellerInfo(BaseModel):
    id: str
    name: str
    shop_name: str | None

    model_config = ConfigDict(from_attributes=True)


class ProductResponse(BaseModel):
    id: str
    title: str
    description: str | None
    category: str
    price: float
    quantity: int
    image_url: str | None = None
    status: str
    seller: SellerInfo

    model_config = ConfigDict(from_attributes=True)


class ProductCreateRequest(BaseModel):
    title: str
    description: str | None = None
    category: str
    price: float = Field(gt=0)
    quantity: int = Field(gt=0)


class ProductUpdateRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    price: float | None = None
    quantity: int | None = None

    model_config = ConfigDict(from_attributes=True)
