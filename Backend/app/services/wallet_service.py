from decimal import Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.eversend import EversendClient
from models.user import User
from models.wallet import Wallet
from models.wallet_transaction import TransactionStatus, WalletTransaction, WalletType


def get_user_wallet(db: Session, user: User) -> Wallet | None:
    return db.query(Wallet).filter(Wallet.user_id == user.id).one_or_none()


def get_wallet_transactions(db: Session, wallet: Wallet) -> list[WalletTransaction]:
    return db.query(WalletTransaction).filter(WalletTransaction.wallet_id == wallet.id).order_by(WalletTransaction.created_at.desc()).all()


def create_topup(db: Session, wallet: Wallet, amount: Decimal, provider: str) -> tuple[WalletTransaction, dict[str, str]]:
    transaction = WalletTransaction(
        wallet_id=wallet.id,
        type=WalletType.topup,
        amount=amount,
        description=f"Top-up via {provider}",
        status=TransactionStatus.pending,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    client = EversendClient()
    response = client.create_collection(float(amount), provider)
    transaction.eversend_reference = response.reference
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction, {"eversend_reference": response.reference, "payment_link_or_prompt": response.payment_link_or_prompt, "status": transaction.status.value}


def create_withdrawal(db: Session, wallet: Wallet, amount: Decimal, provider: str, phone_number: str) -> tuple[WalletTransaction, dict[str, str]]:
    try:
        locked_wallet = db.execute(select(Wallet).where(Wallet.id == wallet.id).with_for_update()).scalar_one()
        if locked_wallet.balance < amount:
            raise ValueError("Insufficient wallet balance")
        transaction = WalletTransaction(
            wallet_id=locked_wallet.id,
            type=WalletType.withdrawal,
            amount=-amount,
            description=f"Withdrawal to {provider} {phone_number}",
            status=TransactionStatus.pending,
        )
        db.add(transaction)
        db.flush()
        db.commit()
    except Exception:
        db.rollback()
        raise

    client = EversendClient()
    response = client.create_payout(float(amount), provider, phone_number)
    transaction.eversend_reference = response.reference
    transaction.status = TransactionStatus.pending
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction, {"eversend_reference": response.reference, "status": transaction.status.value}


def handle_eversend_webhook(db: Session, payload: dict[str, object], signature: str | None, raw_body: bytes) -> WalletTransaction:
    from app.core.eversend import EversendClient

    if signature is None or not EversendClient().verify_webhook(signature, raw_body):
        raise ValueError("Invalid webhook signature")

    reference = str(payload.get("reference", ""))
    status_value = str(payload.get("status", "")).lower()
    amount = Decimal(str(payload.get("amount", "0")))
    transaction = db.query(WalletTransaction).filter(WalletTransaction.eversend_reference == reference).one_or_none()
    if transaction is None:
        raise ValueError("Transaction not found")
    if transaction.status != TransactionStatus.pending:
        return transaction

    if status_value in {"success", "completed", "confirmed"}:
        transaction.status = TransactionStatus.completed
        wallet = db.get(Wallet, transaction.wallet_id)
        if transaction.type == WalletType.topup:
            wallet.balance = wallet.balance + amount
        elif transaction.type == WalletType.withdrawal:
            wallet.balance = wallet.balance + transaction.amount
        db.add(wallet)
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    transaction.status = TransactionStatus.failed
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    return transaction
