from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Text, DateTime, Boolean, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class User(Base):
    """User account — free prediction allowance + pay-per-round credits via payments."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_primary_owner: Mapped[bool] = mapped_column(Boolean, default=False)
    is_suspended: Mapped[bool] = mapped_column(Boolean, default=False)

    free_predictions_used: Mapped[int] = mapped_column(Integer, default=0)
    free_predictions_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    registration_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    def to_public(self, free_allowance: int = 1, price_naira: int = 100, unused_credits: int = 0):
        free_remaining = max(0, free_allowance - (self.free_predictions_used or 0))
        if free_remaining > 0:
            plan = "free_available"
        elif unused_credits > 0:
            plan = "credit_available"
        else:
            plan = "needs_payment"
        return {
            "id": self.id,
            "email": self.email,
            "display_name": self.display_name,
            "is_admin": self.is_admin,
            "is_primary_owner": self.is_primary_owner,
            "is_suspended": self.is_suspended,
            "free_predictions_used": self.free_predictions_used or 0,
            "free_predictions_remaining": free_remaining,
            "free_access_used": free_remaining <= 0,
            "unused_payment_credits": unused_credits,
            "price_per_round_naira": price_naira,
            "plan": plan,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Payment(Base):
    """One successful payment unlocks exactly one prediction. Never reuse."""
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("reference", name="uq_payment_reference"),
        Index("ix_payments_user_status", "user_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    reference: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    amount_kobo: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="NGN")
    method: Mapped[str] = mapped_column(String(32), default="paystack")
    purpose: Mapped[str] = mapped_column(String(32), default="prediction_round")

    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    # pending | success | failed | rejected | consumed

    paystack_status: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    channel: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    webhook_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    bank_reference: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    evidence_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    admin_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confirmed_by: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Consumption lock — once set, this payment cannot unlock another prediction
    consumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    prediction_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    round_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "user_id": self.user_id,
            "reference": self.reference,
            "amount_kobo": self.amount_kobo,
            "amount_naira": self.amount_kobo / 100,
            "currency": self.currency,
            "method": self.method,
            "purpose": self.purpose,
            "status": self.status,
            "channel": self.channel,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "consumed_at": self.consumed_at.isoformat() if self.consumed_at else None,
            "prediction_id": self.prediction_id,
            "round_id": self.round_id,
            "bank_reference": self.bank_reference,
            "admin_note": self.admin_note,
        }
