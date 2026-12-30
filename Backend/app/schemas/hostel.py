from pydantic import BaseModel, ConfigDict


class HostelResponse(BaseModel):
    id: str
    name: str
    location: str | None
    distance_km: float | None
    rent_per_semester: float
    description: str | None
    amenities: list[str] | None
    image_urls: list[str] | None = None
    video_url: str | None = None
    total_rooms: int | None = None
    available_rooms: int | None = None
    contact_phone: str | None = None
    surveyed: bool
    listed: bool

    model_config = ConfigDict(from_attributes=True)


class HostelCreateRequest(BaseModel):
    name: str
    location: str | None = None
    distance_km: float | None = None
    rent_per_semester: float
    description: str | None = None
    amenities: list[str] | None = None
    image_urls: list[str] | None = None
    video_url: str | None = None
    total_rooms: int | None = None
    available_rooms: int | None = None
    contact_phone: str | None = None
    surveyed: bool = False


class HostelReserveResponse(BaseModel):
    message: str
    reservation_fee: float
    remaining_balance: float
    contact_phone: str | None = None
