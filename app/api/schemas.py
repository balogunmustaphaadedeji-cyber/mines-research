from typing import Optional, List
from pydantic import BaseModel, Field


class GuestSessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class AdminLoginRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=128)


class ResearchRequest(BaseModel):
    server_seed: str
    client_seed: str
    nonce: Optional[str] = None
    combination_method: str = "direct"
    mine_count: int = Field(3, ge=1, le=24)
    notes: Optional[str] = None
    actual_mine_positions: Optional[List[int]] = None
    supplied_hash: Optional[str] = None


class InitPaymentRequest(BaseModel):
    callback_url: str
    method: str = "paystack"


class VerifyPaymentRequest(BaseModel):
    reference: str


class PredictRequest(BaseModel):
    previous_mines: List[int] = Field(..., min_length=3, max_length=3)
    client_seed: str = Field(..., min_length=1)
    server_seed: Optional[str] = None
    server_seed_hash: Optional[str] = None
    seed_status: str = "unknown"
    nonce: Optional[str] = None
    combination_method: str = "direct"
    payment_reference: Optional[str] = None


class ReviewSubmit(BaseModel):
    outcome_label: str = Field(..., description="4/4 | 3/4 | 2/4 | 1/4 | 0/4 | abandoned | unknown")
    actual_mine_positions: Optional[List[int]] = None
    stake_amount_naira: Optional[float] = None
    financial_outcome: Optional[str] = None
    financial_profit_naira: Optional[float] = None
    screenshot_url: Optional[str] = None
    comments: Optional[str] = None


class AdminReviewAction(BaseModel):
    admin_notes: Optional[str] = None
    admin_verified: Optional[bool] = None
    admin_flagged: Optional[bool] = None


class AdminSettingsUpdate(BaseModel):
    price_per_round_naira: Optional[float] = None
    free_predictions_per_account: Optional[int] = None
    history_retention_hours: Optional[int] = None
    payments_enabled: Optional[bool] = None
    prediction_enabled: Optional[bool] = None
    maintenance_mode: Optional[bool] = None
    announcement: Optional[str] = None
    active_algorithm_version: Optional[str] = None


class PaymentMethodUpdate(BaseModel):
    enabled: Optional[bool] = None
    instructions: Optional[str] = None
    config_json: Optional[dict] = None
