import json
import secrets
import urllib.request
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

import jwt
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from core.dependencies import get_current_user, get_db
from core.security import create_access_token
from models.user import User, UserRole
from schemas.auth import CompleteProfileRequest, LoginRequest, RegisterRequest, TokenResponse, UserResponse, UserWithWalletResponse
from services.auth_service import apply_seller, authenticate_user, register_seller, register_user
from services.wallet_service import get_user_wallet
from core.config import settings

router = APIRouter()

UPLOAD_FOLDER = Path(settings.upload_directory)
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)


def set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=900,
        path="/",
    )


def build_user_response(user, wallet=None):
    response = UserWithWalletResponse(
        id=user.id,
        name=user.name,
        phone=user.phone,
        phone_pending=bool(getattr(user, "phone_pending", False)),
        email=user.email,
        role=user.role.value if hasattr(user.role, "value") else user.role,
        seller_status=user.seller_status.value if hasattr(user.seller_status, "value") else user.seller_status,
        shop_name=user.shop_name,
        campus=user.campus,
        student_id=user.student_id,
        id_document_url=user.id_document_url,
        created_at=user.created_at,
        updated_at=user.updated_at,
        wallet_id=wallet.id if wallet else None,
        balance=float(wallet.balance) if wallet else None,
    )
    return response


@router.post("/register", response_model=TokenResponse)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    if db.query(User).filter((User.email == payload.email) | (User.phone == payload.phone)).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email or phone already registered")
    user = register_user(db, payload)
    token = create_access_token(subject=user.id)
    wallet = get_user_wallet(db, user)
    # Set token as httpOnly cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=900,
        path="/"
    )
    return TokenResponse(access_token=token, user=build_user_response(user, wallet))


@router.post("/register-seller", response_model=TokenResponse)
async def register_seller_endpoint(
    name: str = Form(...),
    phone: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    shop_name: str = Form(...),
    campus: str = Form(...),
    category: str = Form(...),
    bio: str | None = Form(None),
    student_id: str = Form(...),
    id_document: UploadFile = File(...),
    response: Response = None,
    db: Session = Depends(get_db),
):
    if db.query(User).filter((User.email == email) | (User.phone == phone)).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email or phone already registered")
    safe_filename = Path(id_document.filename).name
    filename = f"seller_{uuid4().hex}_{safe_filename}"
    file_path = UPLOAD_FOLDER / filename
    contents = await id_document.read()
    file_path.write_bytes(contents)
    id_document_url = f"/uploads/{filename}"
    user = register_seller(
        db,
        name,
        phone,
        email,
        password,
        shop_name,
        campus,
        category,
        bio,
        student_id,
        id_document_url,
    )
    token = create_access_token(subject=user.id)
    wallet = get_user_wallet(db, user)
    # Set token as httpOnly cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=900,
        path="/"
    )
    return TokenResponse(access_token=token, user=build_user_response(user, wallet))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token(subject=user.id)
    wallet = get_user_wallet(db, user)
    # Set token as httpOnly cookie
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=900,
        path="/"
    )
    return TokenResponse(access_token=token, user=build_user_response(user, wallet))


@router.patch("/complete-profile", response_model=UserResponse)
def complete_profile(payload: CompleteProfileRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    phone = (payload.phone or "").strip()
    if not phone:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone number is required")

    existing = db.query(User).filter(User.phone == phone, User.id != user.id).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Phone number is already in use")

    user.phone = phone
    user.phone_pending = False
    db.commit()
    db.refresh(user)
    return build_user_response(user)


@router.post("/apply-seller", response_model=UserResponse)
async def apply_seller_endpoint(
    shop_name: str = Form(...),
    campus: str = Form(...),
    student_id: str = Form(...),
    id_document: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    filename = f"{user.id}_{id_document.filename}"
    file_path = UPLOAD_FOLDER / filename
    contents = await id_document.read()
    file_path.write_bytes(contents)
    id_document_url = f"/uploads/{filename}"
    updated_user = apply_seller(db, user, shop_name, campus, student_id, id_document_url)
    return UserResponse(
        id=updated_user.id,
        name=updated_user.name,
        phone=updated_user.phone,
        email=updated_user.email,
        role=updated_user.role.value if hasattr(updated_user.role, "value") else updated_user.role,
        seller_status=updated_user.seller_status.value if hasattr(updated_user.seller_status, "value") else updated_user.seller_status,
        shop_name=updated_user.shop_name,
        campus=updated_user.campus,
        student_id=updated_user.student_id,
        id_document_url=updated_user.id_document_url,
        created_at=updated_user.created_at,
        updated_at=updated_user.updated_at,
    )


def _fetch_json(url: str, data: dict | None = None, headers: dict | None = None):
    payload = None
    request_headers = headers.copy() if headers else {}
    if data is not None:
        payload = urlencode(data).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
    request = urllib.request.Request(url, data=payload, headers=request_headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


@router.get("/google")
def google_login():
    if not settings.google_client_id:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Google OAuth is not configured")

    state = secrets.token_urlsafe(32)
    callback_url = settings.google_redirect_uri or "https://campus-base.onrender.com/api/auth/google/callback"
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": callback_url,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
    }

    redirect = RedirectResponse(
        url=f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}",
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )
    redirect.set_cookie(
        key="google_oauth_state",
        value=state,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=300,
        path="/",
    )
    return redirect


@router.get("/google/callback")
def google_callback(request: Request, code: str | None = None, state: str | None = None, db: Session = Depends(get_db)):
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Google OAuth is not configured")

    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Google authorization code")

    cookie_state = request.cookies.get("google_oauth_state")
    if not state or not cookie_state or state != cookie_state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google OAuth state mismatch or missing")

    callback_url = settings.google_redirect_uri or "https://campus-base.onrender.com/api/auth/google/callback"
    token_data = _fetch_json(
        "https://oauth2.googleapis.com/token",
        {
            "code": code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": callback_url,
            "grant_type": "authorization_code",
        },
    )
    id_token = token_data.get("id_token")
    if not id_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google token exchange did not return an id_token")

    signing_key = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs").get_signing_key_from_jwt(id_token)
    payload = jwt.decode(
        id_token,
        signing_key.key,
        algorithms=["RS256"],
        audience=settings.google_client_id,
        issuer="https://accounts.google.com",
    )

    if not payload.get("email_verified"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google email is not verified")

    email = payload.get("email")
    name = payload.get("name") or email.split("@", 1)[0] if email else "Google User"
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Google profile did not return an email")

    user = db.query(User).filter(User.email == email).one_or_none()
    if not user:
        user = User(
            name=name,
            phone=f"pending-{uuid4().hex}",
            phone_pending=True,
            email=email,
            password_hash=f"google-oauth:{secrets.token_urlsafe(32)}",
            role=UserRole.buyer,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(subject=user.id)
    redirect_url = f"{settings.frontend_url}/marketplace.html"
    redirect = RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)
    redirect.delete_cookie(key="google_oauth_state", path="/")
    set_auth_cookie(redirect, token)
    return redirect


@router.get("/facebook")
def facebook_login():
    if not settings.facebook_app_id:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Facebook OAuth is not configured")

    state = secrets.token_urlsafe(32)
    callback_url = settings.facebook_redirect_uri or "http://localhost:8000/api/auth/facebook/callback"
    params = {
        "client_id": settings.facebook_app_id,
        "redirect_uri": callback_url,
        "state": state,
        "scope": "email,public_profile",
    }

    redirect = RedirectResponse(
        url=f"https://www.facebook.com/v21.0/dialog/oauth?{urlencode(params)}",
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )
    redirect.set_cookie(
        key="facebook_oauth_state",
        value=state,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=300,
        path="/",
    )
    return redirect


@router.get("/facebook/callback")
def facebook_callback(request: Request, code: str | None = None, state: str | None = None, db: Session = Depends(get_db)):
    if not settings.facebook_app_id or not settings.facebook_app_secret:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Facebook OAuth is not configured")

    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Facebook authorization code")

    cookie_state = request.cookies.get("facebook_oauth_state")
    if not state or not cookie_state or state != cookie_state:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Facebook OAuth state mismatch or missing")

    callback_url = settings.facebook_redirect_uri or "http://localhost:8000/api/auth/facebook/callback"
    token_url = f"https://graph.facebook.com/v21.0/oauth/access_token?{urlencode({
        'client_id': settings.facebook_app_id,
        'redirect_uri': callback_url,
        'client_secret': settings.facebook_app_secret,
        'code': code,
    })}"
    token_data = _fetch_json(token_url)
    access_token = token_data.get("access_token")
    if not access_token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Facebook token exchange failed")

    profile_url = f"https://graph.facebook.com/me?{urlencode({
        'fields': 'id,name,email',
        'access_token': access_token,
    })}"
    profile_data = _fetch_json(profile_url)
    email = profile_data.get("email")
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Facebook login requires email access to create your account")

    name = profile_data.get("name") or email.split("@", 1)[0]
    user = db.query(User).filter(User.email == email).one_or_none()
    if not user:
        user = User(
            name=name,
            phone=f"pending-{uuid4().hex}",
            phone_pending=True,
            email=email,
            password_hash=f"facebook-oauth:{secrets.token_urlsafe(32)}",
            role=UserRole.buyer,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(subject=user.id)
    redirect_url = f"{settings.frontend_url}/marketplace.html"
    redirect = RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)
    redirect.delete_cookie(key="facebook_oauth_state", path="/")
    set_auth_cookie(redirect, token)
    return redirect


@router.get("/me", response_model=UserWithWalletResponse)
def me(db: Session = Depends(get_db), user=Depends(get_current_user)):
    wallet = get_user_wallet(db, user)
    return build_user_response(user, wallet)


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(key="access_token", path="/", samesite="none", secure=True)
    response.delete_cookie(key="refresh_token", path="/", samesite="none", secure=True)
    return {"message": "Logged out"}
