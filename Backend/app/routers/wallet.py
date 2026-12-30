from decimal import Decimal
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.eversend import EversendClient
from core.dependencies import get_current_user, get_db
from schemas.wallet import (
    WalletResponse,
    WalletTopupRequest,
    WalletTopupResponse,
    WalletWithdrawRequest,
    WalletWithdrawResponse,
)
from services.wallet_service import (
    create_topup,
    create_withdrawal,
    get_user_wallet,
    get_wallet_transactions,
    handle_eversend_webhook,
)

router = APIRouter()


@router.get("", response_model=WalletResponse)
def wallet(db: Session = Depends(get_db), user=Depends(get_current_user)):
    wallet = get_user_wallet(db, user)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found")
    transactions = get_wallet_transactions(db, wallet)
    return WalletResponse(
        wallet_id=wallet.id,
        balance=float(wallet.balance),
        transactions=transactions,
    )


@router.post("/topup", response_model=WalletTopupResponse)
def topup(payload: WalletTopupRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    wallet = get_user_wallet(db, user)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found")
    if payload.amount <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Amount must be positive")
    transaction, response = create_topup(db, wallet, Decimal(payload.amount), payload.provider)
    return WalletTopupResponse(**response)


@router.post("/topup/webhook")
async def topup_webhook(request: Request, x_eversend_signature: str | None = Header(None), db: Session = Depends(get_db)):
    raw_body = await request.body()
    if x_eversend_signature is None or not EversendClient().verify_webhook(x_eversend_signature, raw_body):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")
    payload = await request.json()
    try:
        transaction = handle_eversend_webhook(db, payload, x_eversend_signature, raw_body)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return {"message": "Webhook processed", "reference": transaction.eversend_reference, "status": transaction.status.value}


@router.post("/withdraw", response_model=WalletWithdrawResponse)
def withdraw(payload: WalletWithdrawRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    wallet = get_user_wallet(db, user)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found")
    if payload.amount <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Amount must be positive")
    try:
        transaction, response = create_withdrawal(db, wallet, Decimal(payload.amount), payload.provider, payload.phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return WalletWithdrawResponse(**response)
