from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, Payment
from app.models.prediction import Prediction, RoundReview, new_round_id
from app.api.schemas import PredictRequest, ReviewSubmit
from app.services.prediction_engine import (
    PredictionInput, run_exhaustive_prediction, random_baseline_success_rate,
    TOTAL_COMBINATIONS, MINE_COUNT, CANDIDATE_COUNT, ALGORITHM_VERSION,
)
from app.services import settings_service as ss

router = APIRouter(prefix="/predict", tags=["predict"])


@router.get("/config")
async def predict_config(db: AsyncSession = Depends(get_db)):
    all_s = await ss.get_all_settings(db)
    baseline = random_baseline_success_rate()
    p4 = baseline.get("prob_all_four_safe_random", 0) if isinstance(baseline, dict) else baseline
    return {
        "grid_size": 25,
        "mine_count": MINE_COUNT,
        "candidate_count": CANDIDATE_COUNT,
        "combinations": TOTAL_COMBINATIONS,
        "algorithm_version": all_s.get("active_algorithm_version", ALGORITHM_VERSION),
        "random_baseline_4of4": p4,
        "price_per_round_naira": (await ss.get_price_kobo(db)) / 100,
        "free_predictions_per_account": await ss.get_free_allowance(db),
        "history_retention_hours": await ss.get_retention_hours(db),
        "prediction_enabled": all_s.get("prediction_enabled", True),
        "disclaimer": (
            "Experimental research suggestions only — not guaranteed safe tiles. "
            "Not a verified winning system. Users play independently with their own funds."
        ),
    }


async def _consume_access(db: AsyncSession, user: User, payment_reference: str | None) -> dict:
    """Free if available, else consume exactly one successful unconsumed payment."""
    free_allowance = await ss.get_free_allowance(db)
    used = user.free_predictions_used or 0

    if used < free_allowance:
        user.free_predictions_used = used + 1
        user.free_predictions_used_at = datetime.utcnow()
        await db.flush()
        return {"is_free": True, "payment_id": None, "amount_kobo": 0, "payment": None}

    payment = None
    if payment_reference:
        payment = (await db.execute(
            select(Payment).where(
                Payment.reference == payment_reference,
                Payment.user_id == user.id,
                Payment.status == "success",
                Payment.consumed_at.is_(None),
            )
        )).scalar_one_or_none()

    if not payment:
        # Try any unused successful payment for this user
        payment = (await db.execute(
            select(Payment).where(
                Payment.user_id == user.id,
                Payment.status == "success",
                Payment.consumed_at.is_(None),
            ).order_by(Payment.created_at.asc()).limit(1)
        )).scalar_one_or_none()

    if not payment:
        price = await ss.get_price_kobo(db)
        raise HTTPException(
            402,
            detail={
                "message": f"Payment required. Pay ₦{price / 100:.0f} for one prediction.",
                "price_naira": price / 100,
                "code": "payment_required",
            },
        )

    payment.consumed_at = datetime.utcnow()
    await db.flush()
    return {
        "is_free": False,
        "payment_id": payment.id,
        "amount_kobo": payment.amount_kobo,
        "payment": payment,
    }


@router.post("/run")
async def predict_run(
    req: PredictRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    all_s = await ss.get_all_settings(db)
    if all_s.get("maintenance_mode"):
        raise HTTPException(503, "System is under maintenance.")
    if not all_s.get("prediction_enabled", True):
        raise HTTPException(503, "Predictions are currently disabled.")

    # Validate previous mines
    mines = req.previous_mines
    if len(set(mines)) != 3 or any(m < 1 or m > 25 for m in mines):
        raise HTTPException(400, "previous_mines must be 3 unique positions 1-25")

    access = await _consume_access(db, user, req.payment_reference)

    pin = PredictionInput(
        previous_mines=mines,
        client_seed=req.client_seed,
        server_seed=req.server_seed,
        server_seed_hash=req.server_seed_hash,
        seed_status=req.seed_status,
        nonce=req.nonce,
        combination_method=req.combination_method,
    )
    result = run_exhaustive_prediction(pin)

    retention = await ss.get_retention_hours(db)
    expires = datetime.utcnow() + timedelta(hours=retention)
    algo = all_s.get("active_algorithm_version", ALGORITHM_VERSION)

    pred = Prediction(
        user_id=user.id,
        round_id=new_round_id(),
        previous_mines=mines,
        client_seed=req.client_seed,
        server_seed=req.server_seed,
        server_seed_hash=req.server_seed_hash,
        seed_status=req.seed_status,
        nonce=req.nonce,
        predicted_positions=result.get("candidates") or result.get("predicted_positions") or [],
        combination_score=result.get("combination_score"),
        algorithm_version=algo,
        operations=result.get("operations"),
        duration_seconds=result.get("duration_seconds"),
        reliability=result.get("reliability"),
        result_json=result,
        payment_id=access["payment_id"],
        amount_paid_kobo=access["amount_kobo"],
        is_free=access["is_free"],
        status="active",
        expires_at=expires,
    )
    db.add(pred)
    await db.flush()

    if access["payment"] is not None:
        access["payment"].consumed_by_prediction_id = pred.id
        await db.flush()

    return {
        "round_id": pred.round_id,
        "prediction_id": pred.id,
        "predicted_positions": pred.predicted_positions,
        "algorithm_version": pred.algorithm_version,
        "is_free": pred.is_free,
        "amount_paid_kobo": pred.amount_paid_kobo,
        "expires_at": expires.isoformat(),
        "result": result,
        "disclaimer": (
            "Experimental research suggestions only — not guaranteed safe tiles."
        ),
    }


@router.get("/my-rounds")
async def my_rounds(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Prediction).where(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc()).limit(50)
    )).scalars().all()

    out = []
    for p in rows:
        review = (await db.execute(
            select(RoundReview).where(RoundReview.prediction_id == p.id)
        )).scalar_one_or_none()
        out.append({
            "round_id": p.round_id,
            "prediction_id": p.id,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "predicted_positions": p.predicted_positions,
            "algorithm_version": p.algorithm_version,
            "is_free": p.is_free,
            "status": p.status,
            "expires_at": p.expires_at.isoformat() if p.expires_at else None,
            "has_review": review is not None,
            "review": review.to_dict() if review else None,
        })
    return {"rounds": out}


@router.get("/rounds/{round_id}")
async def get_round(
    round_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    p = (await db.execute(
        select(Prediction).where(Prediction.round_id == round_id, Prediction.user_id == user.id)
    )).scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Round not found")
    review = (await db.execute(
        select(RoundReview).where(RoundReview.prediction_id == p.id)
    )).scalar_one_or_none()
    return {
        "round_id": p.round_id,
        "prediction_id": p.id,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "previous_mines": p.previous_mines,
        "predicted_positions": p.predicted_positions,
        "algorithm_version": p.algorithm_version,
        "is_free": p.is_free,
        "status": p.status,
        "result": p.result_json,
        "review": review.to_dict() if review else None,
    }


@router.post("/rounds/{round_id}/review")
async def submit_review(
    round_id: str,
    body: ReviewSubmit,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    p = (await db.execute(
        select(Prediction).where(Prediction.round_id == round_id, Prediction.user_id == user.id)
    )).scalar_one_or_none()
    if not p:
        raise HTTPException(404, "Round not found")

    existing = (await db.execute(
        select(RoundReview).where(RoundReview.prediction_id == p.id)
    )).scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Review already submitted for this round")

    valid_labels = {"4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"}
    if body.outcome_label not in valid_labels:
        raise HTTPException(400, f"outcome_label must be one of {valid_labels}")

    safe_map = {"4/4": 4, "3/4": 3, "2/4": 2, "1/4": 1, "0/4": 0, "abandoned": -1, "unknown": -2}
    review = RoundReview(
        prediction_id=p.id,
        round_id=p.round_id,
        user_id=user.id,
        safe_count_reported=safe_map[body.outcome_label],
        outcome_label=body.outcome_label,
        actual_mine_positions=body.actual_mine_positions,
        stake_amount_naira=body.stake_amount_naira,
        financial_outcome=body.financial_outcome,
        financial_profit_naira=body.financial_profit_naira,
        screenshot_url=body.screenshot_url,
        comments=body.comments,
    )
    db.add(review)
    await db.flush()
    return review.to_dict()


@router.get("/performance/public")
async def public_performance(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count()).select_from(RoundReview))).scalar() or 0
    by_label = {}
    for label in ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]:
        c = (await db.execute(
            select(func.count()).select_from(RoundReview).where(RoundReview.outcome_label == label)
        )).scalar() or 0
        by_label[label] = c
    baseline = random_baseline_success_rate()
    return {
        "total_reviewed": total,
        "by_outcome": by_label,
        "random_baseline": baseline,
        "note": "All outcomes are user-submitted and unverified. Not official accuracy metrics.",
    }
