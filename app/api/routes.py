from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, delete
import csv
import io
import json

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    hash_password, verify_password, create_access_token,
    get_current_user, require_admin,
)
from app.models.user import User, Payment
from app.models.round import Round
from app.models.prediction import Prediction, RoundReview
from app.models.settings import PaymentMethod, AlgorithmVersion, AdminAuditLog
from app.api.schemas import (
    RegisterRequest, LoginRequest, ResearchRequest, CalculateRequest,
    InitPaymentRequest, VerifyPaymentRequest, BankTransferSubmit,
    AdminSettingsUpdate, PaymentMethodUpdate, AdminReviewAction,
)
from app.services.hash_engine import analyse_seeds
from app.services.board_engine import run_all_candidates, list_algorithms
from app.services import paystack as ps
from app.services import settings_service as ss

router = APIRouter()
settings = get_settings()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


# ---------- Health / public ----------

@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    ready, msg = ps.payments_ready()
    price = await ss.get_price_kobo(db)
    free = await ss.get_free_allowance(db)
    retention = await ss.get_retention_hours(db)
    all_s = await ss.get_all_settings(db)
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "board_algorithm_status": "NO_VERIFIED_ALGORITHM",
        "payments_enabled": all_s.get("payments_enabled", settings.PAYMENTS_ENABLED),
        "payments_ready": ready,
        "paystack_mode": settings.PAYSTACK_MODE,
        "price_per_round_naira": price / 100,
        "free_predictions_per_account": free,
        "history_retention_hours": retention,
        "maintenance_mode": all_s.get("maintenance_mode", False),
        "announcement": all_s.get("announcement", ""),
        "message": "Spribe does not publish the exact SHA-512 → mine-position mapping. Predictions are experimental research suggestions, not guarantees.",
    }


@router.get("/algorithms")
async def algorithms():
    return {
        "algorithms": list_algorithms(),
        "global_status": "NO_VERIFIED_ALGORITHM",
        "note": "All candidates remain UNVERIFIED until proven on multiple independent completed rounds.",
    }


# ---------- Auth ----------

@router.post("/auth/register")
async def register(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    email = req.email.lower().strip()
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing:
        raise HTTPException(400, "Email already registered")

    ip = client_ip(request)
    # Simple IP rate limit
    day_ago = datetime.utcnow() - timedelta(days=1)
    ip_count = (await db.execute(
        select(func.count()).select_from(User).where(
            User.registration_ip == ip, User.created_at >= day_ago
        )
    )).scalar() or 0
    if ip_count >= settings.MAX_ACCOUNTS_PER_IP_PER_DAY:
        raise HTTPException(429, "Too many accounts from this network today.")

    is_admin = bool(settings.ADMIN_EMAIL and email == settings.ADMIN_EMAIL.lower())
    user = User(
        email=email,
        password_hash=hash_password(req.password),
        display_name=req.display_name or email.split("@")[0],
        is_admin=is_admin,
        is_primary_owner=is_admin,
        registration_ip=ip,
    )
    db.add(user)
    await db.flush()

    # Seed defaults
    await ss.ensure_default_payment_methods(db)
    await ss.ensure_default_algorithm(db)

    token = create_access_token(user.id, user.email)
    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    return {"token": token, "user": user.to_public(free, int(price / 100), 0)}


@router.post("/auth/login")
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    email = req.email.lower().strip()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    if user.is_suspended:
        raise HTTPException(403, "Account suspended")
    user.last_login_at = datetime.utcnow()
    await db.flush()
    token = create_access_token(user.id, user.email)
    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    return {"token": token, "user": user.to_public(free, int(price / 100), 0)}


@router.get("/auth/me")
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    unused = (await db.execute(
        select(func.count()).select_from(Payment).where(
            Payment.user_id == user.id,
            Payment.status == "success",
            Payment.consumed_at.is_(None),
        )
    )).scalar() or 0
    return user.to_public(free, int(price / 100), unused)


# ---------- Payments (pay-per-round: ₦100 default, one payment = one prediction) ----------

@router.get("/payments/config")
async def payments_config(db: AsyncSession = Depends(get_db)):
    ready, msg = ps.payments_ready()
    price = await ss.get_price_kobo(db)
    methods = (await db.execute(
        select(PaymentMethod).where(PaymentMethod.enabled == True).order_by(PaymentMethod.sort_order)
    )).scalars().all()
    all_s = await ss.get_all_settings(db)
    return {
        "payments_enabled": all_s.get("payments_enabled", settings.PAYMENTS_ENABLED),
        "payments_ready": ready,
        "message": msg if not ready else "ok",
        "price_per_round_naira": price / 100,
        "price_per_round_kobo": price,
        "currency": settings.CURRENCY,
        "public_key": settings.PAYSTACK_PUBLIC_KEY if all_s.get("payments_enabled", settings.PAYMENTS_ENABLED) else "",
        "methods": [
            {"code": m.code, "name": m.name, "instructions": m.instructions}
            for m in methods
        ],
        "bank_transfer_instructions": all_s.get("bank_transfer_instructions", ""),
    }


@router.post("/payments/initialize")
async def payments_initialize(
    req: InitPaymentRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    all_s = await ss.get_all_settings(db)
    if not all_s.get("payments_enabled", settings.PAYMENTS_ENABLED):
        raise HTTPException(503, "Payments are currently disabled.")
    if all_s.get("maintenance_mode"):
        raise HTTPException(503, "System is under maintenance.")

    method_row = (await db.execute(
        select(PaymentMethod).where(
            PaymentMethod.code == req.method,
            PaymentMethod.enabled == True,
        )
    )).scalar_one_or_none()
    if req.method not in ("paystack", "bank_transfer") or not method_row:
        raise HTTPException(400, "Selected payment method is unavailable.")

    price = await ss.get_price_kobo(db)
    if price <= 0:
        raise HTTPException(503, "The configured price per round is invalid.")

    reference = ps.new_reference(user.id, "round")

    payment = Payment(
        user_id=user.id,
        reference=reference,
        amount_kobo=price,
        currency=settings.CURRENCY,
        method=req.method,
        purpose="prediction_round",
        status="pending",
    )
    db.add(payment)
    await db.flush()

    if req.method == "bank_transfer":
        return {
            "reference": reference,
            "amount_naira": price / 100,
            "method": "bank_transfer",
            "instructions": all_s.get("bank_transfer_instructions", ""),
            "message": "Complete the bank transfer and submit your transaction reference. One payment unlocks one prediction after confirmation.",
        }

    ready, msg = ps.payments_ready()
    if not ready:
        raise HTTPException(503, msg)

    try:
        data = await ps.initialize_transaction(
            email=user.email,
            amount_kobo=price,
            reference=reference,
            callback_url=req.callback_url,
            metadata={"user_id": user.id, "purpose": "prediction_round", "payment_id": payment.id},
        )
    except Exception as e:
        payment.status = "failed"
        await db.flush()
        raise HTTPException(502, f"Paystack error: {e}")

    return {
        "authorization_url": data.get("authorization_url"),
        "access_code": data.get("access_code"),
        "reference": reference,
        "amount_naira": price / 100,
        "method": "paystack",
    }


@router.post("/payments/verify")
async def payments_verify(
    req: VerifyPaymentRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payment = (await db.execute(
        select(Payment).where(Payment.reference == req.reference, Payment.user_id == user.id)
    )).scalar_one_or_none()
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment.method != "paystack":
        raise HTTPException(400, "Only Paystack payments can be verified through Paystack.")
    if payment.status in ("success", "consumed") and payment.webhook_processed:
        free = await ss.get_free_allowance(db)
        price = await ss.get_price_kobo(db)
        unused = (await db.execute(
            select(func.count()).select_from(Payment).where(
                Payment.user_id == user.id, Payment.status == "success", Payment.consumed_at.is_(None)
            )
        )).scalar() or 0
        return {
            "status": "success",
            "payment": payment.to_dict(),
            "already_processed": True,
            "user": user.to_public(free, int(price / 100), unused),
        }
    try:
        data = await ps.verify_transaction(req.reference)
    except Exception as e:
        raise HTTPException(502, f"Verify failed: {e}")
    return await _mark_payment_success(db, payment, data)


async def _mark_payment_success(db: AsyncSession, payment: Payment, paystack_data: dict):
    """Validate and idempotently mark a single payment as successful."""
    # Lock the row even when called by a webhook; concurrent verify/webhook
    # deliveries must not race to change the same payment.
    payment = (await db.execute(
        select(Payment).where(Payment.id == payment.id).with_for_update()
    )).scalar_one()

    if payment.status in ("success", "consumed") and payment.webhook_processed:
        user = (await db.execute(select(User).where(User.id == payment.user_id))).scalar_one_or_none()
        free = await ss.get_free_allowance(db)
        price = await ss.get_price_kobo(db)
        unused = 0
        if user:
            unused = (await db.execute(
                select(func.count()).select_from(Payment).where(
                    Payment.user_id == user.id, Payment.status == "success", Payment.consumed_at.is_(None)
                )
            )).scalar() or 0
        return {
            "status": "success",
            "payment": payment.to_dict(),
            "already_processed": True,
            "user": user.to_public(free, int(price / 100), unused) if user else None,
        }

    # Never let a Paystack event confirm a bank-transfer record, or vice versa.
    if payment.method == "paystack":
        try:
            ps.validate_success_payload(
                paystack_data,
                expected_reference=payment.reference,
                expected_amount_kobo=payment.amount_kobo,
                expected_currency=payment.currency,
                expected_user_id=payment.user_id,
                expected_payment_id=payment.id,
            )
        except ValueError as exc:
            payment.status = "failed"
            payment.paystack_status = "validation_failed"
            payment.webhook_processed = True
            await db.flush()
            raise HTTPException(400, str(exc))
    elif payment.method == "bank_transfer":
        if paystack_data.get("source") != "admin_bank_confirmation":
            raise HTTPException(400, "Bank transfers require admin confirmation.")
    else:
        raise HTTPException(400, "Unsupported payment method.")

    status_ps = (paystack_data.get("status") or "").lower()
    if status_ps != "success":
        payment.status = "failed"
        payment.paystack_status = status_ps or "unknown"
        payment.webhook_processed = True
        await db.flush()
        raise HTTPException(400, f"Payment not successful: {status_ps or 'unknown'}")

    payment.status = "success"
    payment.paystack_status = status_ps
    payment.channel = paystack_data.get("channel")
    payment.verified_at = datetime.utcnow()
    payment.webhook_processed = True
    await db.flush()

    user = (await db.execute(select(User).where(User.id == payment.user_id))).scalar_one_or_none()
    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    unused = 0
    if user:
        unused = (await db.execute(
            select(func.count()).select_from(Payment).where(
                Payment.user_id == user.id, Payment.status == "success", Payment.consumed_at.is_(None)
            )
        )).scalar() or 0
    return {
        "status": "success",
        "payment": payment.to_dict(),
        "already_processed": False,
        "user": user.to_public(free, int(price / 100), unused) if user else None,
        "message": "Payment confirmed. You have one prediction credit. Generate a prediction to use it.",
    }


@router.post("/payments/webhook")
async def payments_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("x-paystack-signature")
    if not ps.verify_webhook_signature(body, signature):
        raise HTTPException(400, "Invalid signature")

    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Invalid JSON payload")
    event = payload.get("event")
    data = payload.get("data") or {}
    if event != "charge.success":
        return {"received": True, "ignored": event}

    reference = data.get("reference")
    if not reference:
        return {"received": True, "error": "no reference"}

    payment = (await db.execute(select(Payment).where(Payment.reference == reference))).scalar_one_or_none()
    if not payment:
        return {"received": True, "error": "payment not found"}
    if payment.method != "paystack":
        return {"received": True, "ignored": "not a Paystack payment"}
    if payment.webhook_processed:
        return {"received": True, "already_processed": True}

    try:
        await _mark_payment_success(db, payment, data)
    except HTTPException:
        pass
    return {"received": True}


@router.post("/payments/bank-submit")
async def bank_submit(
    req: BankTransferSubmit,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payment = (await db.execute(
        select(Payment).where(Payment.reference == req.reference, Payment.user_id == user.id)
    )).scalar_one_or_none()
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment.method != "bank_transfer":
        raise HTTPException(400, "This payment was not created as a bank transfer.")
    if payment.status != "pending":
        raise HTTPException(400, f"Payment already {payment.status}")
    payment.bank_reference = req.bank_reference
    payment.evidence_url = req.evidence_url
    await db.flush()
    return {"status": "pending_review", "payment": payment.to_dict()}


@router.get("/payments/history")
async def payment_history(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(50)
    )).scalars().all()
    return {"payments": [p.to_dict() for p in rows]}


# ---------- Admin payment confirmation ----------

@router.get("/admin/payments/pending")
async def admin_pending_payments(
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        select(Payment).where(
            Payment.method == "bank_transfer",
            Payment.status == "pending",
            Payment.bank_reference.isnot(None),
        ).order_by(Payment.created_at.asc())
    )).scalars().all()
    return {"payments": [p.to_dict() for p in rows]}


@router.post("/admin/payments/{payment_id}/confirm")
async def admin_confirm_payment(
    payment_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    payment = (await db.execute(select(Payment).where(Payment.id == payment_id))).scalar_one_or_none()
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment.method != "bank_transfer":
        raise HTTPException(400, "Only bank transfer payments can be confirmed manually")
    if payment.status != "pending":
        raise HTTPException(400, f"Only pending bank transfers can be confirmed (current: {payment.status}).")
    if not payment.bank_reference:
        raise HTTPException(400, "No bank reference submitted yet")

    result = await _mark_payment_success(
        db, payment, {"status": "success", "channel": "bank_transfer", "source": "admin_bank_confirmation"}
    )
    payment.confirmed_by = admin.id
    await ss.log_admin_action(db, admin.id, "confirm_payment", "payment", str(payment_id),
                              {"reference": payment.reference}, client_ip(request))
    await db.flush()
    return result

@router.post("/admin/payments/{payment_id}/reject")
async def admin_reject_payment(
    payment_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    payment = (await db.execute(select(Payment).where(Payment.id == payment_id))).scalar_one_or_none()
    if not payment:
        raise HTTPException(404, "Payment not found")
    if payment.method != "bank_transfer" or payment.status != "pending":
        raise HTTPException(400, "Only pending bank-transfer payments can be rejected.")
    payment.status = "rejected"
    payment.confirmed_by = admin.id
    await ss.log_admin_action(db, admin.id, "reject_payment", "payment", str(payment_id),
                              {"reference": payment.reference}, client_ip(request))
    await db.flush()
    return {"status": "rejected", "payment": payment.to_dict()}


# ---------- Research (kept) ----------

@router.post("/research/analyse")
async def research_analyse(
    req: ResearchRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Research analysis is free / available to logged-in users (not gated by prediction credits)
    result = analyse_seeds(
        server_seed=req.server_seed,
        client_seed=req.client_seed,
        nonce=req.nonce,
        method=req.combination_method,
        supplied_hash=req.supplied_hash,
    )
    candidates = run_all_candidates(
        sha512_hex=result.get("sha512_hash") or "",
        decimal_str=str(result.get("decimal_value") or "0"),
        mine_count=req.mine_count,
        actual_mines=req.actual_mine_positions,
    )
    rnd = Round(
        user_id=user.id,
        server_seed=req.server_seed,
        client_seed=req.client_seed,
        nonce=req.nonce,
        combined_string=result.get("combined_string"),
        combination_method=req.combination_method,
        sha512_hash=result.get("sha512_hash"),
        decimal_value=str(result.get("decimal_value")) if result.get("decimal_value") is not None else None,
        supplied_hash=req.supplied_hash,
        hash_verification=result.get("hash_verification", "NOT_CHECKED"),
        mine_count=req.mine_count,
        notes=req.notes,
        actual_mine_positions=req.actual_mine_positions,
        candidate_results=candidates,
        best_match_algorithm=candidates.get("best_match_algorithm") if isinstance(candidates, dict) else None,
        any_exact_match=bool(candidates.get("any_exact_match")) if isinstance(candidates, dict) else False,
    )
    db.add(rnd)
    await db.flush()
    return {"round": rnd.to_dict(), "analysis": result, "candidates": candidates}


@router.get("/research/history")
async def research_history(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        select(Round).where(Round.user_id == user.id).order_by(Round.created_at.desc()).limit(50)
    )).scalars().all()
    return {"rounds": [r.to_dict(include_seeds=False) for r in rows]}


# ---------- Admin Settings ----------

@router.get("/admin/settings")
async def admin_get_settings(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    return await ss.get_all_settings(db)


@router.put("/admin/settings")
async def admin_update_settings(
    req: AdminSettingsUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    updates = req.model_dump(exclude_unset=True)
    if "price_per_round_naira" in updates and updates["price_per_round_naira"] is not None:
        naira = float(updates.pop("price_per_round_naira"))
        if naira < 0:
            raise HTTPException(400, "Price cannot be negative")
        await ss.set_setting(db, "price_per_round_naira", naira, admin.id)
        await ss.set_setting(db, "price_per_round_kobo", int(round(naira * 100)), admin.id)
        updates.pop("price_per_round_kobo", None)
    
    for k, v in updates.items():
        if v is not None:
            await ss.set_setting(db, k, v, admin.id)

    await ss.log_admin_action(db, admin.id, "update_settings", "app_settings", None, updates, client_ip(request))
    return await ss.get_all_settings(db)


@router.get("/admin/payment-methods")
async def admin_payment_methods(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    await ss.ensure_default_payment_methods(db)
    rows = (await db.execute(select(PaymentMethod).order_by(PaymentMethod.sort_order))).scalars().all()
    return {
        "methods": [
            {"id": m.id, "code": m.code, "name": m.name, "enabled": m.enabled,
             "instructions": m.instructions, "config_json": m.config_json, "sort_order": m.sort_order}
            for m in rows
        ]
    }


@router.patch("/admin/payment-methods/{code}")
async def admin_update_payment_method(
    code: str,
    req: PaymentMethodUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    m = (await db.execute(select(PaymentMethod).where(PaymentMethod.code == code))).scalar_one_or_none()
    if not m:
        raise HTTPException(404, "Method not found")
    if req.enabled is not None:
        m.enabled = req.enabled
    if req.instructions is not None:
        m.instructions = req.instructions
    if req.config_json is not None:
        m.config_json = req.config_json
    await ss.log_admin_action(db, admin.id, "update_payment_method", "payment_method", code,
                              req.model_dump(exclude_unset=True), client_ip(request))
    await db.flush()
    return {"ok": True}


# ---------- Admin Round Review Centre ----------

@router.get("/admin/reviews/stats")
async def admin_review_stats(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    total_preds = (await db.execute(select(func.count()).select_from(Prediction))).scalar() or 0
    paid = (await db.execute(select(func.count()).select_from(Prediction).where(Prediction.is_free == False))).scalar() or 0
    free = (await db.execute(select(func.count()).select_from(Prediction).where(Prediction.is_free == True))).scalar() or 0
    total_reviews = (await db.execute(select(func.count()).select_from(RoundReview))).scalar() or 0
    awaiting = (await db.execute(
        select(func.count()).select_from(RoundReview).where(RoundReview.admin_verified == False)
    )).scalar() or 0

    labels = ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]
    by_label = {}
    for lab in labels:
        by_label[lab] = (await db.execute(
            select(func.count()).select_from(RoundReview).where(RoundReview.outcome_label == lab)
        )).scalar() or 0

    stake_sum = (await db.execute(
        select(func.coalesce(func.sum(RoundReview.stake_amount_naira), 0))
    )).scalar() or 0

    return {
        "total_predictions": total_preds,
        "total_paid_predictions": paid,
        "total_free_predictions": free,
        "total_submitted_reviews": total_reviews,
        "reviews_awaiting_verification": awaiting,
        "outcomes": by_label,
        "user_reported_stake_total_naira": float(stake_sum),
    }


@router.get("/admin/reviews")
async def admin_list_reviews(
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    outcome: Optional[str] = None,
    user_id: Optional[int] = None,
    algorithm_version: Optional[str] = None,
    verified: Optional[bool] = None,
    limit: int = 50,
    offset: int = 0,
):
    q = select(RoundReview).order_by(RoundReview.created_at.desc())
    if outcome:
        q = q.where(RoundReview.outcome_label == outcome)
    if user_id:
        q = q.where(RoundReview.user_id == user_id)
    if verified is not None:
        q = q.where(RoundReview.admin_verified == verified)
    if algorithm_version:
        # join via prediction
        q = q.join(Prediction, Prediction.id == RoundReview.prediction_id).where(
            Prediction.algorithm_version == algorithm_version
        )
    q = q.limit(min(limit, 200)).offset(offset)
    rows = (await db.execute(q)).scalars().all()
    return {"reviews": [r.to_dict() for r in rows]}


@router.get("/admin/reviews/{review_id}")
async def admin_get_review(
    review_id: int,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    rev = (await db.execute(select(RoundReview).where(RoundReview.id == review_id))).scalar_one_or_none()
    if not rev:
        raise HTTPException(404, "Review not found")
    pred = (await db.execute(select(Prediction).where(Prediction.id == rev.prediction_id))).scalar_one_or_none()
    return {
        "review": rev.to_dict(),
        "prediction": pred.to_dict(include_sensitive=True) if pred else None,
    }


@router.patch("/admin/reviews/{review_id}")
async def admin_update_review(
    review_id: int,
    req: AdminReviewAction,
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    rev = (await db.execute(select(RoundReview).where(RoundReview.id == review_id))).scalar_one_or_none()
    if not rev:
        raise HTTPException(404, "Review not found")
    # Never silently change the user's reported outcome numbers
    if req.admin_notes is not None:
        rev.admin_notes = req.admin_notes
    if req.admin_verified is not None:
        rev.admin_verified = req.admin_verified
        if req.admin_verified:
            rev.verified_by = admin.id
            rev.verified_at = datetime.utcnow()
    if req.admin_flagged is not None:
        rev.admin_flagged = req.admin_flagged
    rev.updated_at = datetime.utcnow()
    await ss.log_admin_action(db, admin.id, "update_review", "round_review", str(review_id),
                              req.model_dump(exclude_unset=True), client_ip(request))
    await db.flush()
    return rev.to_dict()


# ---------- Algorithm performance ----------

@router.get("/admin/performance")
async def admin_performance(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    from app.services.prediction_engine import random_baseline_success_rate

    reviews = (await db.execute(select(RoundReview))).scalars().all()
    total = len(reviews)
    counts = {k: 0 for k in ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]}
    for r in reviews:
        if r.outcome_label in counts:
            counts[r.outcome_label] += 1

    scored = counts["4/4"] + counts["3/4"] + counts["2/4"] + counts["1/4"] + counts["0/4"]
    safe_tile_rate = None
    if scored > 0:
        # Average safe tiles / 4
        total_safe = (
            counts["4/4"] * 4 + counts["3/4"] * 3 + counts["2/4"] * 2 +
            counts["1/4"] * 1 + counts["0/4"] * 0
        )
        safe_tile_rate = total_safe / (scored * 4)

    rates = {k: (v / total if total else 0) for k, v in counts.items()}
    baseline = random_baseline_success_rate().get("prob_all_four_safe_random", 0)

    # By algorithm version
    by_ver = {}
    preds = (await db.execute(select(Prediction))).scalars().all()
    pred_map = {p.id: p.algorithm_version for p in preds}
    for r in reviews:
        ver = pred_map.get(r.prediction_id, "unknown")
        if ver not in by_ver:
            by_ver[ver] = {k: 0 for k in counts}
            by_ver[ver]["total"] = 0
        by_ver[ver]["total"] += 1
        if r.outcome_label in by_ver[ver]:
            by_ver[ver][r.outcome_label] += 1

    return {
        "sample_size": total,
        "scored_sample_size": scored,
        "outcome_counts": counts,
        "outcome_rates": rates,
        "overall_safe_tile_rate": safe_tile_rate,
        "random_baseline_4of4": baseline,
        "by_algorithm_version": by_ver,
        "note": (
            "Do not claim superiority over random without statistically sufficient independent evidence. "
            "Financial win/loss is user-reported and unverified unless separately confirmed."
        ),
        "disclaimer": "NO_VERIFIED_ALGORITHM",
    }


# ---------- 48-hour cleanup ----------

@router.post("/admin/cleanup-expired")
async def cleanup_expired(
    request: Request,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Delete expired prediction + review records. Preserve payments & audit logs."""
    now = datetime.utcnow()
    # Find expired predictions
    expired = (await db.execute(
        select(Prediction).where(
            Prediction.expires_at.isnot(None),
            Prediction.expires_at < now,
        )
    )).scalars().all()
    ids = [p.id for p in expired]
    deleted_reviews = 0
    if ids:
        # Delete reviews first
        res = await db.execute(delete(RoundReview).where(RoundReview.prediction_id.in_(ids)))
        deleted_reviews = res.rowcount or 0
        await db.execute(delete(Prediction).where(Prediction.id.in_(ids)))
    await ss.log_admin_action(db, admin.id, "cleanup_expired", "predictions", None,
                              {"deleted_predictions": len(ids), "deleted_reviews": deleted_reviews},
                              client_ip(request))
    await db.flush()
    return {
        "deleted_predictions": len(ids),
        "deleted_reviews": deleted_reviews,
        "message": "Payment and audit records were preserved.",
    }


@router.get("/admin/users")
async def admin_users(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(User).order_by(User.created_at.desc()).limit(200))).scalars().all()
    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    return {"users": [u.to_public(free, int(price / 100), 0) for u in rows]}


@router.get("/admin/audit-logs")
async def admin_audit_logs(
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    limit: int = 100,
):
    rows = (await db.execute(
        select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(min(limit, 500))
    )).scalars().all()
    return {
        "logs": [
            {
                "id": l.id,
                "created_at": l.created_at.isoformat() if l.created_at else None,
                "admin_id": l.admin_id,
                "action": l.action,
                "target_type": l.target_type,
                "target_id": l.target_id,
                "details": l.details_json,
                "ip": l.ip_address,
            }
            for l in rows
        ]
    }
