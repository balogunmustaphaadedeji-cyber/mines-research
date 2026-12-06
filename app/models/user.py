from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Text, DateTime, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class User(Base):
    """Anonymous guest session. No email/password. Identified by server-issued session_token."""
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_session_token", "session_token"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    session_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    # Display label only (Guest-xxxx)
    display_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    is_suspended: Mapped[bool] = mapped_column(Boolean, default=False)

    free_predictions_used: Mapped[int] = mapped_column(Integer, default=0)
    free_predictions_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    registration_ip: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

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
            "display_name": self.display_name or f"Guest-{self.id}",
            "is_guest": True,
            "is_admin": False,
            "is_suspended": self.is_suspended,
            "free_predictions_used": self.free_predictions_used or 0,
            "free_predictions_remaining": free_remaining,
            "free_access_used": free_remaining <= 0,
            "unused_payment_credits": unused_credits,
            "price_per_round_naira": price_naira,
            "plan": plan,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "session_notice": (
                "This is an anonymous guest session. Clearing browser data or switching devices "
                "may permanently lose access to this session and its history."
            ),
        }


class Payment(Base):
    """One successful payment unlocks exactly one prediction. Never reuse."""
    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_user_status", "user_id", "status"),
        Index("ix_payments_reference", "reference"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    reference: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    amount_kobo: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="NGN")
    method: Mapped[str] = mapped_column(String(32), default="paystack")
    purpose: Mapped[str] = mapped_column(String(64), default="prediction_round")

    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    # pending | success | failed | abandoned
    paystack_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    paystack_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Set when the payment is used for a prediction — prevents double unlock
    consumed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    consumed_by_prediction_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Webhook / verification tracking
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    webhook_processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "reference": self.reference,
            "amount_kobo": self.amount_kobo,
            "amount_naira": self.amount_kobo / 100,
            "currency": self.currency,
            "method": self.method,
            "status": self.status,
            "consumed": self.consumed_at is not None,
            "consumed_at": self.consumed_at.isoformat() if self.consumed_at else None,
        }
