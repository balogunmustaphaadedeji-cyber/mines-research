from typing import Optional, List
from pydantic import BaseModel, Field, model_validator


class ResearchRequest(BaseModel):
    server_seed: str = Field(..., min_length=1)
    client_seed: str = Field(..., min_length=1)
    nonce: Optional[str] = None
    supplied_hash: Optional[str] = None
    mine_count: int = Field(..., ge=1, le=24)
    combination_method: str = "direct"
    actual_mine_positions: Optional[List[int]] = None
    notes: Optional[str] = None
    save: bool = True

    @model_validator(mode="after")
    def validate_actual_mine_positions(self):
        positions = self.actual_mine_positions
        if positions is not None:
            if len(positions) != self.mine_count:
                raise ValueError("actual_mine_positions must contain exactly mine_count positions")
            if len(set(positions)) != len(positions):
                raise ValueError("actual_mine_positions must not contain duplicates")
            if any(position < 1 or position > 25 for position in positions):
                raise ValueError("actual_mine_positions must be between 1 and 25")
        return self


class CalculateRequest(BaseModel):
    server_seed: str = Field(..., min_length=1)
    client_seed: str = Field(..., min_length=1)
    combination_method: str = "direct"
    supplied_hash: Optional[str] = None
    nonce: Optional[str] = None
