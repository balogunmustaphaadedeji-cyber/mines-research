from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Text, DateTime, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class Round(Base):
    """Historical research rounds (seed analysis). Retained for research; not auto-deleted."""
    __tablename__ = "rounds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, index=True, nullable=True)

    server_seed: Mapped[str] = mapped_column(Text, nullable=False)
    client_seed: Mapped[str] = mapped_column(Text, nullable=False)
    nonce: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    combined_string: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    combination_method: Mapped[str] = mapped_column(String(64), default="direct")

    sha512_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decimal_value: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    supplied_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    hash_verification: Mapped[str] = mapped_column(String(32), default="NOT_CHECKED")

    mine_count: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    actual_mine_positions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    candidate_results: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    best_match_algorithm: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    any_exact_match: Mapped[bool] = mapped_column(Boolean, default=False)
    research_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def to_dict(self, include_seeds: bool = True):
        d = {
            "id": self.id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "user_id": self.user_id,
            "combination_method": self.combination_method,
            "sha512_hash": self.sha512_hash,
            "decimal_value": self.decimal_value,
            "hash_verification": self.hash_verification,
            "mine_count": self.mine_count,
            "notes": self.notes,
            "actual_mine_positions": self.actual_mine_positions,
            "candidate_results": self.candidate_results,
            "best_match_algorithm": self.best_match_algorithm,
            "any_exact_match": self.any_exact_match,
        }
        if include_seeds:
            d.update({
                "server_seed": self.server_seed,
                "client_seed": self.client_seed,
                "nonce": self.nonce,
                "combined_string": self.combined_string,
                "supplied_hash": self.supplied_hash,
            })
        return d
