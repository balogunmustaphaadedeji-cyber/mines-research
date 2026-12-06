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
    """
    Free if available, else consume exactly one successful unconsumed payment.
    Marks payment consumed immediately to prevent double-use.
    """
    # Serialize all access consumption for this account. On PostgreSQL the row
    # lock prevents simultaneous requests from claiming multiple free predictions.
    locked_user = (await db.execute(
        select(User).where(User.id == user.id).with_for_update()
    )).scalar_one()

    free_allowance = await ss.get_free_allowance(db)
    used = locked_user.free_predictions_used or 0

    if used < free_allowance:
        locked_user.free_predictions_used = used + 1
        locked_user.free_predictions_used_at = datetime.utcnow()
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
            ).with_for_update()
        )).scalar_one_or_none()
    else:
        payment = (await db.execute(
            select(Payment).where(
                Payment.user_id == user.id,
                Payment.status == "success",
                Payment.consumed_at.is_(None),
            ).order_by(Payment.verified_at.asc().nullsfirst()).limit(1).with_for_update()
        )).scalar_one_or_none()

    if not payment:
        price = await ss.get_price_kobo(db)
        raise HTTPException(
            402,
            f"No free predictions remaining and no unused payment credit. "
            f"Pay ₦{price / 100:.0f} for one prediction round.",
        )

    # Lock this payment to one prediction
    payment.consumed_at = datetime.utcnow()
    payment.status = "consumed"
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
        raise HTTPException(503, "Predictions are temporarily disabled.")

    if req.seed_status not in ("hidden", "revealed", "unknown"):
        raise HTTPException(400, "seed_status must be hidden, revealed, or unknown")
    if req.seed_status == "revealed" and not req.server_seed:
        raise HTTPException(400, "seed_status=revealed requires server_seed")

    mines = req.previous_mines
    if len(set(mines)) != 3 or any(m < 1 or m > 25 for m in mines):
        raise HTTPException(400, "previous_mines must be 3 unique integers from 1 to 25")

    access = await _consume_access(db, user, getattr(req, "payment_reference", None))

    try:
        inp = PredictionInput(
            previous_mines=req.previous_mines,
            client_seed=req.client_seed,
            server_seed=req.server_seed,
            server_seed_hash=req.server_seed_hash,
            seed_status=req.seed_status,
            nonce=req.nonce,
            combination_method=getattr(req, "combination_method", None) or "direct",
        )
        result = run_exhaustive_prediction(inp)
    except Exception as e:
        # Refund free or un-consume payment on engine failure
        if access["is_free"]:
            user.free_predictions_used = max(0, (user.free_predictions_used or 1) - 1)
            await db.flush()
        elif access.get("payment"):
            p = access["payment"]
            p.consumed_at = None
            p.status = "success"
            await db.flush()
        raise HTTPException(500, f"Prediction engine error: {e}")

    retention = await ss.get_retention_hours(db)
    expires = datetime.utcnow() + timedelta(hours=retention)
    round_id = new_round_id()
    algo = all_s.get("active_algorithm_version", ALGORITHM_VERSION)

    pred = Prediction(
        user_id=user.id,
        round_id=round_id,
        previous_mines=req.previous_mines,
        client_seed=req.client_seed,
        server_seed=req.server_seed,
        server_seed_hash=req.server_seed_hash,
        seed_status=req.seed_status,
        nonce=req.nonce,
        predicted_positions=result.get("candidates") or result.get("predicted_positions") or [],
        combination_score=result.get("combination_score") or result.get("score"),
        algorithm_version=algo,
        operations=result.get("operations"),
        duration_seconds=result.get("duration_seconds"),
        reliability=result.get("reliability"),
        result_json=result,
        payment_id=access.get("payment_id"),
        amount_paid_kobo=access.get("amount_kobo", 0),
        is_free=access["is_free"],
        status="active",
        review_status="pending",
        expires_at=expires,
    )
    db.add(pred)
    await db.flush()

    if access.get("payment"):
        access["payment"].prediction_id = pred.id
        access["payment"].round_id = round_id
        await db.flush()

    return {
        "round_id": round_id,
        "prediction_id": pred.id,
        "candidates": pred.predicted_positions,
        "predicted_positions": pred.predicted_positions,
        "algorithm_version": pred.algorithm_version,
        "combination_score": pred.combination_score,
        "operations": pred.operations,
        "duration_seconds": pred.duration_seconds,
        "reliability": pred.reliability,
        "is_free": pred.is_free,
        "amount_paid_naira": (pred.amount_paid_kobo or 0) / 100,
        "expires_at": expires.isoformat(),
        "history_retention_hours": retention,
        "disclaimer": (
            "Experimental research suggestion only. Not a guaranteed winning system. "
            "Play independently with your own funds. This app never holds your stakes."
        ),
        "result": result,
    }


@router.get("/my-rounds")
async def my_rounds(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db), limit: int = 30):
    rows = (await db.execute(
        select(Prediction).where(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc()).limit(min(limit, 100))
    )).scalars().all()
    out = []
    for p in rows:
        d = p.to_dict(include_sensitive=False)
        rev = (await db.execute(select(RoundReview).where(RoundReview.prediction_id == p.id))).scalar_one_or_none()
        d["review"] = rev.to_dict() if rev else None
        out.append(d)
    return {
        "rounds": out,
        "notice": "Detailed prediction history is retained for a limited time (default 48 hours) then deleted. Payment records are preserved.",
    }


@router.get("/rounds/{round_id}")
async def get_round(round_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    pred = (await db.execute(
        select(Prediction).where(Prediction.round_id == round_id, Prediction.user_id == user.id)
    )).scalar_one_or_none()
    if not pred:
        raise HTTPException(404, "Round not found or expired")
    rev = (await db.execute(select(RoundReview).where(RoundReview.prediction_id == pred.id))).scalar_one_or_none()
    return {"prediction": pred.to_dict(include_sensitive=True), "review": rev.to_dict() if rev else None}


@router.post("/rounds/{round_id}/review")
async def submit_review(round_id: str, req: ReviewSubmit, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    pred = (await db.execute(
        select(Prediction).where(Prediction.round_id == round_id, Prediction.user_id == user.id)
    )).scalar_one_or_none()
    if not pred:
        raise HTTPException(404, "Round not found or expired")
    existing = (await db.execute(select(RoundReview).where(RoundReview.prediction_id == pred.id))).scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Review already submitted for this round")

    valid = {"4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"}
    if req.outcome_label not in valid:
        raise HTTPException(400, f"outcome_label must be one of {sorted(valid)}")
    label_to_count = {"4/4": 4, "3/4": 3, "2/4": 2, "1/4": 1, "0/4": 0, "abandoned": -1, "unknown": -2}
    safe_count = label_to_count[req.outcome_label]
    fin = req.financial_outcome
    if fin and fin not in ("win", "loss", "break_even", "not_reported"):
        raise HTTPException(400, "financial_outcome invalid")

    rev = RoundReview(
        prediction_id=pred.id,
        round_id=pred.round_id,
        user_id=user.id,
        safe_count_reported=safe_count,
        outcome_label=req.outcome_label,
        actual_mine_positions=req.actual_mine_positions,
        stake_amount_naira=req.stake_amount_naira,
        financial_outcome=fin or "not_reported",
        financial_profit_naira=req.financial_profit_naira,
        screenshot_url=req.screenshot_url,
        comments=req.comments,
    )
    db.add(rev)
    pred.review_status = "submitted"
    pred.status = "reviewed"
    if req.actual_mine_positions:
        pred.actual_mines = req.actual_mine_positions
        if safe_count >= 0:
            pred.outcome_safe_count = safe_count
            pred.outcome_hit_count = 4 - safe_count if safe_count <= 4 else None
            pred.outcome_all_safe = safe_count == 4
    await db.flush()
    return {
        "review": rev.to_dict(),
        "message": "Review submitted. Safe-tile accuracy and financial outcome are stored separately. Financial results are user-reported and unverified.",
    }


@router.get("/performance/public")
async def public_performance(db: AsyncSession = Depends(get_db)):
    baseline = random_baseline_success_rate()
    p4 = baseline.get("prob_all_four_safe_random", 0) if isinstance(baseline, dict) else baseline
    total = (await db.execute(select(func.count()).select_from(RoundReview))).scalar() or 0
    counts = {}
    for lab in ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]:
        counts[lab] = (await db.execute(
            select(func.count()).select_from(RoundReview).where(RoundReview.outcome_label == lab)
        )).scalar() or 0
    scored = sum(counts[k] for k in ["4/4", "3/4", "2/4", "1/4", "0/4"])
    safe_rate = None
    if scored > 0:
        total_safe = counts["4/4"] * 4 + counts["3/4"] * 3 + counts["2/4"] * 2 + counts["1/4"] * 1
        safe_rate = total_safe / (scored * 4)
    return {
        "sample_size": total,
        "scored_sample_size": scored,
        "outcome_counts": counts,
        "overall_safe_tile_rate": safe_rate,
        "random_baseline_4of4": p4,
        "disclaimer": (
            "Based only on user-submitted reviews. Sample sizes may be small. "
            "NO_VERIFIED_ALGORITHM. Reports are not independently verified."
        ),
    }
