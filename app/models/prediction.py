from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Text, DateTime, JSON, Float, Boolean, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
import uuid


def new_round_id() -> str:
    return str(uuid.uuid4())


class Prediction(Base):
    """A single prediction round. Expires after history_retention_hours."""
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_user_created", "user_id", "created_at"),
        Index("ix_predictions_round_id", "round_id"),
        Index("ix_predictions_expires", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)

    user_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)
    round_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, default=new_round_id)

    # Input
    previous_mines: Mapped[list] = mapped_column(JSON, nullable=False)
    client_seed: Mapped[str] = mapped_column(Text, nullable=False)
    server_seed: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    server_seed_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    seed_status: Mapped[str] = mapped_column(String(32), default="unknown")
    nonce: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    # Output
    predicted_positions: Mapped[list] = mapped_column(JSON, nullable=False)  # 4 tiles
    combination_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    algorithm_version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    operations: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reliability: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    result_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Payment linkage
    payment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    amount_paid_kobo: Mapped[int] = mapped_column(Integer, default=0)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)

    # Status
    status: Mapped[str] = mapped_column(String(32), default="active")  # active | reviewed | expired
    review_status: Mapped[str] = mapped_column(String(32), default="pending")  # pending | submitted | verified | flagged

    def to_dict(self, include_sensitive: bool = False):
        d = {
            "id": self.id,
            "round_id": self.round_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "user_id": self.user_id,
            "previous_mines": self.previous_mines,
            "client_seed": self.client_seed if include_sensitive else None,
            "server_seed": self.server_seed if include_sensitive else None,
            "server_seed_hash": self.server_seed_hash,
            "seed_status": self.seed_status,
            "nonce": self.nonce if include_sensitive else None,
            "predicted_positions": self.predicted_positions,
            "combination_score": self.combination_score,
            "algorithm_version": self.algorithm_version,
            "operations": self.operations,
            "duration_seconds": self.duration_seconds,
            "reliability": self.reliability,
            "payment_id": self.payment_id,
            "amount_paid_kobo": self.amount_paid_kobo,
            "amount_paid_naira": (self.amount_paid_kobo or 0) / 100,
            "is_free": self.is_free,
            "status": self.status,
            "review_status": self.review_status,
        }
        return d


class RoundReview(Base):
    """User-submitted outcome for a prediction round."""
    __tablename__ = "round_reviews"
    __table_args__ = (
        Index("ix_reviews_prediction", "prediction_id"),
        Index("ix_reviews_user", "user_id"),
        Index("ix_reviews_outcome", "safe_count_reported"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    prediction_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    round_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    # Core outcome (accuracy measurement)
    # 4,3,2,1,0 or -1=abandoned, -2=unknown
    safe_count_reported: Mapped[int] = mapped_column(Integer, nullable=False)
    outcome_label: Mapped[str] = mapped_column(String(32), nullable=False)
    # "4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"

    # Optional details
    actual_mine_positions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    stake_amount_naira: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    # User-reported financial result (unverified)
    financial_outcome: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # "win" | "loss" | "break_even" | "not_reported"
    financial_profit_naira: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    screenshot_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Admin
    admin_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    admin_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    admin_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "prediction_id": self.prediction_id,
            "round_id": self.round_id,
            "user_id": self.user_id,
            "safe_count_reported": self.safe_count_reported,
            "outcome_label": self.outcome_label,
            "actual_mine_positions": self.actual_mine_positions,
            "stake_amount_naira": self.stake_amount_naira,
            "financial_outcome": self.financial_outcome,
            "financial_profit_naira": self.financial_profit_naira,
            "screenshot_url": self.screenshot_url,
            "comments": self.comments,
            "admin_verified": self.admin_verified,
            "admin_flagged": self.admin_flagged,
            "admin_notes": self.admin_notes,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
        }
