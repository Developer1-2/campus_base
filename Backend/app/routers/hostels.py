from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from core.config import settings
from core.dependencies import get_current_user, get_db, require_role
from core.upload_validation import save_uploaded_file, validate_uploaded_file
from schemas.hostel import HostelCreateRequest, HostelReserveResponse, HostelResponse
from services.hostel_service import create_hostel, get_hostel, list_all_hostels, list_listed_hostels, reserve_hostel, resolve_hostel_contact_phone

router = APIRouter()
UPLOAD_FOLDER = Path(settings.upload_directory)
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


@router.get("", response_model=list[HostelResponse])
def list_hostels(
    q: str | None = Query(None),
    max_distance_km: float | None = Query(None, ge=0),
    min_rent: float | None = Query(None, ge=0),
    max_rent: float | None = Query(None, ge=0),
    amenities: list[str] | None = Query(None),
    sort: str | None = Query(None),
    db: Session = Depends(get_db),
):
    hostels = list_listed_hostels(db, q, max_distance_km, min_rent, max_rent, amenities, sort)
    return [
        HostelResponse(
            id=h.id,
            name=h.name,
            location=h.location,
            distance_km=float(h.distance_km) if h.distance_km is not None else None,
            rent_per_semester=float(h.rent_per_semester),
            description=h.description,
            amenities=h.amenities,
            image_urls=h.image_urls,
            video_url=h.video_url,
            total_rooms=h.total_rooms,
            available_rooms=h.available_rooms,
            contact_phone=resolve_hostel_contact_phone(db, h),
            surveyed=h.surveyed,
            listed=h.listed,
        )
        for h in hostels
    ]


@router.get("/admin/all", response_model=list[HostelResponse])
def list_all_hostels_endpoint(db: Session = Depends(get_db), user=Depends(require_role("admin"))):
    return [HostelResponse.model_validate(hostel) for hostel in list_all_hostels(db)]


@router.get("/{hostel_id}", response_model=HostelResponse)
def retrieve_hostel(hostel_id: str, db: Session = Depends(get_db)):
    hostel = get_hostel(db, hostel_id)
    if not hostel or not hostel.listed:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hostel not found")
    return HostelResponse(
        id=hostel.id,
        name=hostel.name,
        location=hostel.location,
        distance_km=float(hostel.distance_km) if hostel.distance_km is not None else None,
        rent_per_semester=float(hostel.rent_per_semester),
        description=hostel.description,
        amenities=hostel.amenities,
        image_urls=hostel.image_urls,
        video_url=hostel.video_url,
        total_rooms=hostel.total_rooms,
        available_rooms=hostel.available_rooms,
        contact_phone=resolve_hostel_contact_phone(db, hostel),
        surveyed=hostel.surveyed,
        listed=hostel.listed,
    )


@router.post("", response_model=HostelResponse)
async def create_hostel_endpoint(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(require_role("admin")),
):
    content_type = request.headers.get("content-type", "")

    if content_type.startswith("multipart/form-data"):
        form = await request.form()

        name = (form.get("name") or "").strip()
        if not name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Name is required.")

        location_raw = form.get("location")
        location = location_raw.strip() if location_raw else None

        distance_raw = form.get("distance_km")
        try:
            distance_km = float(distance_raw) if distance_raw not in (None, "") else None
        except (TypeError, ValueError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="distance_km must be a valid number.")

        rent_raw = form.get("rent_per_semester")
        try:
            rent_per_semester = float(rent_raw)
        except (TypeError, ValueError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="rent_per_semester must be a valid number.")

        description_raw = form.get("description")
        description = description_raw.strip() if description_raw else None

        amenities_raw = form.get("amenities")
        amenities = [item.strip() for item in amenities_raw.split(",") if item.strip()] if amenities_raw else None

        total_rooms_raw = form.get("total_rooms")
        try:
            total_rooms = int(float(total_rooms_raw)) if total_rooms_raw not in (None, "") else None
        except (TypeError, ValueError):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="total_rooms must be a valid integer.")
        if total_rooms is None or total_rooms <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="total_rooms is required and must be greater than 0.")

        contact_phone_raw = form.get("contact_phone")
        contact_phone = contact_phone_raw.strip() if contact_phone_raw else None

        surveyed_raw = form.get("surveyed", "false")
        surveyed = str(surveyed_raw).lower() == "true"

        images = [entry for entry in form.getlist("images") if getattr(entry, "filename", None)]
        if len(images) > 6:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You can upload up to 6 images only.")

        video_entries = [entry for entry in form.getlist("video") if getattr(entry, "filename", None)]
        if len(video_entries) > 1:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only one video file is allowed.")

        validated_images: list[tuple[str, bytes]] = []
        for image in images:
            contents = await image.read()
            validate_uploaded_file(image.filename, contents, "image")
            validated_images.append((image.filename, contents))

        video_url = None
        if video_entries:
            video = video_entries[0]
            video_contents = await video.read()
            validate_uploaded_file(video.filename, video_contents, "video")
            video_url = save_uploaded_file(UPLOAD_FOLDER, video.filename, video_contents, "hostel_video")

        image_urls = [save_uploaded_file(UPLOAD_FOLDER, filename, contents, "hostel_image") for filename, contents in validated_images]

        hostel = create_hostel(
            db,
            {
                "name": name,
                "location": location,
                "distance_km": distance_km,
                "rent_per_semester": rent_per_semester,
                "description": description,
                "amenities": amenities,
                "image_urls": image_urls,
                "video_url": video_url,
                "total_rooms": total_rooms,
                "available_rooms": total_rooms,
                "contact_phone": contact_phone,
                "surveyed": surveyed,
            },
        )
        return HostelResponse(
            id=hostel.id,
            name=hostel.name,
            location=hostel.location,
            distance_km=float(hostel.distance_km) if hostel.distance_km is not None else None,
            rent_per_semester=float(hostel.rent_per_semester),
            description=hostel.description,
            amenities=hostel.amenities,
            image_urls=hostel.image_urls,
            video_url=hostel.video_url,
            total_rooms=hostel.total_rooms,
            available_rooms=hostel.available_rooms,
            contact_phone=resolve_hostel_contact_phone(db, hostel),
            surveyed=hostel.surveyed,
            listed=hostel.listed,
        )

    payload = HostelCreateRequest.model_validate(await request.json())
    if payload.total_rooms is None or payload.total_rooms <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="total_rooms is required and must be greater than 0.")
    if payload.contact_phone is not None and not str(payload.contact_phone).strip():
        payload.contact_phone = None
    payload.available_rooms = payload.total_rooms
    hostel = create_hostel(db, payload.model_dump())
    return HostelResponse(
        id=hostel.id,
        name=hostel.name,
        location=hostel.location,
        distance_km=float(hostel.distance_km) if hostel.distance_km is not None else None,
        rent_per_semester=float(hostel.rent_per_semester),
        description=hostel.description,
        amenities=hostel.amenities,
        image_urls=hostel.image_urls,
        video_url=hostel.video_url,
        total_rooms=hostel.total_rooms,
        available_rooms=hostel.available_rooms,
        contact_phone=resolve_hostel_contact_phone(db, hostel),
        surveyed=hostel.surveyed,
        listed=hostel.listed,
    )


@router.post("/{hostel_id}/reserve", response_model=HostelReserveResponse)
def reserve_hostel_endpoint(hostel_id: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    hostel = get_hostel(db, hostel_id)
    if not hostel:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hostel not found")
    try:
        _, wallet = reserve_hostel(db, hostel, user)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return HostelReserveResponse(
        message="Reservation confirmed",
        reservation_fee=40000.0,
        remaining_balance=float(wallet.balance),
        contact_phone=resolve_hostel_contact_phone(db, hostel),
    )
