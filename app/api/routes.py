from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, delete
import json

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_guest_token, create_admin_token, get_current_user, require_admin,
    verify_admin_code, new_session_token,
)
from app.models.user import User, Payment
from app.models.round import Round
from app.models.prediction import Prediction, RoundReview
from app.models.settings import PaymentMethod, AlgorithmVersion, AdminAuditLog
from app.api.schemas import (
    AdminLoginRequest, ResearchRequest,
    InitPaymentRequest, VerifyPaymentRequest,
    AdminSettingsUpdate, PaymentMethodUpdate, AdminReviewAction,
)
from app.services.hash_engine import analyse_seeds
from app.services.board_engine import list_algorithms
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
    all_s = await ss.get_all_settings(db)
    price = await ss.get_price_kobo(db)
    ready, msg = ps.payments_ready()
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "payments_enabled": all_s.get("payments_enabled", settings.PAYMENTS_ENABLED),
        "payments_ready": ready,
        "payments_message": msg if not ready else "ok",
        "prediction_enabled": all_s.get("prediction_enabled", True),
        "maintenance_mode": all_s.get("maintenance_mode", False),
        "announcement": all_s.get("announcement", ""),
        "price_per_round_naira": price / 100,
        "price_per_round_kobo": price,
        "free_predictions": await ss.get_free_allowance(db),
        "history_retention_hours": await ss.get_retention_hours(db),
        "admin_configured": bool(settings.ADMIN_CODE),
    }


@router.get("/algorithms")
async def algorithms():
    return {"algorithms": list_algorithms()}


# ---------- Guest session (no registration) ----------

@router.post("/auth/guest")
async def create_guest_session(request: Request, db: AsyncSession = Depends(get_db)):
    """Create an anonymous guest session. Called automatically when the site opens."""
    all_s = await ss.get_all_settings(db)
    if all_s.get("maintenance_mode"):
        raise HTTPException(503, "System is under maintenance.")

    sid = new_session_token()
    ip = client_ip(request)
    user = User(
        session_token=sid,
        display_name=None,
        registration_ip=ip,
        last_seen_at=datetime.utcnow(),
    )
    db.add(user)
    await db.flush()
    user.display_name = f"Guest-{user.id}"
    await db.flush()

    free = await ss.get_free_allowance(db)
    price = await ss.get_price_kobo(db)
    token = create_guest_token(user.id, sid)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user.to_public(free, int(price / 100), 0),
    }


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
    user.last_seen_at = datetime.utcnow()
    return user.to_public(free, int(price / 100), unused)


# ---------- Admin code login (temporary, env-only) ----------

@router.post("/auth/admin")
async def admin_login(req: AdminLoginRequest, request: Request):
    """Verify ADMIN_CODE from environment. Issues a short-lived admin JWT."""
    ip = client_ip(request)
    verify_admin_code(req.code, ip)
    token = create_admin_token()
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": "admin",
        "expires_hours": settings.ADMIN_JWT_EXPIRE_HOURS,
        "message": "Admin session created. It expires automatically after 2 hours.",
    }


@router.post("/auth/admin/logout")
async def admin_logout(admin: dict = Depends(require_admin)):
    """Client should discard the token. Server-side JWT is short-lived."""
    return {"ok": True, "message": "Admin session ended. Discard the token."}


# ---------- Payments (pay-per-round) ----------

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
            for m in methods if m.code == "paystack"
        ],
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

    price = await ss.get_price_kobo(db)
    reference = ps.new_reference(user.id, "round")

    payment = Payment(
        user_id=user.id,
        reference=reference,
        amount_kobo=price,
        currency=settings.CURRENCY,
        method="paystack",
        purpose="prediction_round",
        status="pending",
    )
    db.add(payment)
    await db.flush()

    # Use guest placeholder email for Paystack (required by API)
    email = f"guest{user.id}@mines-research.local"
    callback = req.callback_url or settings.PAYSTACK_CALLBACK_URL or settings.FRONTEND_URL or ""

    try:
        result = await ps.initialize_transaction(
            email=email,
            amount_kobo=price,
            reference=reference,
            callback_url=callback,
            metadata={"user_id": user.id, "purpose": "prediction_round", "payment_id": payment.id},
        )
    except Exception as e:
        payment.status = "failed"
        raise HTTPException(502, f"Paystack initialization failed: {e}")

    return {
        "reference": reference,
        "authorization_url": result.get("authorization_url"),
        "access_code": result.get("access_code"),
        "amount_kobo": price,
        "amount_naira": price / 100,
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

    if payment.status == "success":
        return {"status": "success", "payment": payment.to_dict(), "already_verified": True}

    try:
        data = await ps.verify_transaction(req.reference)
    except Exception as e:
        raise HTTPException(502, f"Verification failed: {e}")

    await _mark_payment_success(db, payment, data)
    return {"status": payment.status, "payment": payment.to_dict()}


async def _mark_payment_success(db: AsyncSession, payment: Payment, paystack_data: dict):
    """Idempotent: verify amount, currency, status; mark success once."""
    if payment.status == "success":
        return

    status = (paystack_data.get("status") or "").lower()
    amount = int(paystack_data.get("amount") or 0)
    currency = (paystack_data.get("currency") or "").upper()

    if status != "success":
        payment.status = "failed"
        payment.paystack_status = status
        payment.paystack_response = json.dumps(paystack_data)[:4000]
        return

    if amount != payment.amount_kobo:
        payment.status = "failed"
        payment.paystack_status = "amount_mismatch"
        payment.paystack_response = json.dumps(paystack_data)[:4000]
        return

    if currency and currency != payment.currency:
        payment.status = "failed"
        payment.paystack_status = "currency_mismatch"
        return

    payment.status = "success"
    payment.paystack_status = status
    payment.verified_at = datetime.utcnow()
    payment.paystack_response = json.dumps(paystack_data)[:4000]
    await db.flush()


@router.post("/payments/webhook")
async def payments_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("x-paystack-signature", "")

    if not ps.verify_webhook_signature(body, signature):
        raise HTTPException(400, "Invalid signature")

    try:
        event = json.loads(body)
    except Exception:
        raise HTTPException(400, "Invalid JSON")

    event_type = event.get("event", "")
    data = event.get("data") or {}
    reference = data.get("reference")

    if event_type == "charge.success" and reference:
        payment = (await db.execute(
            select(Payment).where(Payment.reference == reference)
        )).scalar_one_or_none()
        if payment and payment.status != "success":
            await _mark_payment_success(db, payment, data)
            payment.webhook_processed_at = datetime.utcnow()
            await db.flush()

    return {"ok": True}


@router.get("/payments/history")
async def payment_history(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(Payment).where(Payment.user_id == user.id).order_by(Payment.created_at.desc()).limit(50)
    )).scalars().all()
    return {"payments": [p.to_dict() for p in rows]}


# ---------- Research (kept) ----------

@router.post("/research/analyse")
async def research_analyse(
    req: ResearchRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = analyse_seeds(
        server_seed=req.server_seed,
        client_seed=req.client_seed,
        nonce=req.nonce,
        combination_method=req.combination_method,
        mine_count=req.mine_count,
        supplied_hash=req.supplied_hash,
        actual_mine_positions=req.actual_mine_positions,
    )
    rnd = Round(
        user_id=user.id,
        server_seed=req.server_seed,
        client_seed=req.client_seed,
        nonce=req.nonce,
        combination_method=req.combination_method,
        mine_count=req.mine_count,
        notes=req.notes,
        actual_mine_positions=req.actual_mine_positions,
        sha512_hash=result.get("sha512_hash"),
        decimal_value=str(result.get("decimal_value")) if result.get("decimal_value") is not None else None,
        hash_verification=result.get("hash_verification", "NOT_CHECKED"),
        candidate_results=result.get("candidate_results"),
        best_match_algorithm=result.get("best_match_algorithm"),
        any_exact_match=result.get("any_exact_match", False),
    )
    db.add(rnd)
    await db.flush()
    return {"round_id": rnd.id, "result": result}


@router.get("/research/history")
async def research_history(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(
        select(Round).where(Round.user_id == user.id).order_by(Round.created_at.desc()).limit(30)
    )).scalars().all()
    return {"rounds": [r.to_dict(include_seeds=False) for r in rows]}


# ---------- Admin Settings ----------

@router.get("/admin/settings")
async def admin_get_settings(admin: dict = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    all_s = await ss.get_all_settings(db)
    # Never expose ADMIN_CODE
    return {
        "settings": all_s,
        "admin_session_expires_hours": settings.ADMIN_JWT_EXPIRE_HOURS,
        "admin_code_configured": bool(settings.ADMIN_CODE),
    }


@router.put("/admin/settings")
async def admin_update_settings(
    req: AdminSettingsUpdate,
    request: Request,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    changes = {}
    if req.price_per_round_naira is not None:
        kobo = int(round(req.price_per_round_naira * 100))
        if kobo < 100:
            raise HTTPException(400, "Price must be at least ₦1")
        await ss.set_setting(db, "price_per_round_kobo", kobo)
        changes["price_per_round_kobo"] = kobo
    if req.free_predictions_per_account is not None:
        await ss.set_setting(db, "free_predictions_per_account", max(0, req.free_predictions_per_account))
        changes["free_predictions_per_account"] = req.free_predictions_per_account
    if req.history_retention_hours is not None:
        await ss.set_setting(db, "history_retention_hours", max(1, req.history_retention_hours))
        changes["history_retention_hours"] = req.history_retention_hours
    if req.payments_enabled is not None:
        await ss.set_setting(db, "payments_enabled", req.payments_enabled)
        changes["payments_enabled"] = req.payments_enabled
    if req.prediction_enabled is not None:
        await ss.set_setting(db, "prediction_enabled", req.prediction_enabled)
        changes["prediction_enabled"] = req.prediction_enabled
    if req.maintenance_mode is not None:
        await ss.set_setting(db, "maintenance_mode", req.maintenance_mode)
        changes["maintenance_mode"] = req.maintenance_mode
    if req.announcement is not None:
        await ss.set_setting(db, "announcement", req.announcement)
        changes["announcement"] = req.announcement
    if req.active_algorithm_version is not None:
        await ss.set_setting(db, "active_algorithm_version", req.active_algorithm_version)
        changes["active_algorithm_version"] = req.active_algorithm_version

    await ss.log_admin_action(
        db, admin_id=0, action="update_settings",
        details=changes, ip=client_ip(request),
    )
    return {"ok": True, "changes": changes}


@router.get("/admin/payment-methods")
async def admin_payment_methods(admin: dict = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(PaymentMethod).order_by(PaymentMethod.sort_order))).scalars().all()
    return {
        "methods": [
            {"code": m.code, "name": m.name, "enabled": m.enabled, "instructions": m.instructions}
            for m in rows
        ]
    }


@router.patch("/admin/payment-methods/{code}")
async def admin_update_payment_method(
    code: str,
    body: PaymentMethodUpdate,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    m = (await db.execute(select(PaymentMethod).where(PaymentMethod.code == code))).scalar_one_or_none()
    if not m:
        raise HTTPException(404, "Method not found")
    if body.enabled is not None:
        m.enabled = body.enabled
    if body.instructions is not None:
        m.instructions = body.instructions
    if body.config_json is not None:
        m.config_json = body.config_json
    await db.flush()
    return {"ok": True}


# ---------- Admin reviews & performance ----------

@router.get("/admin/reviews/stats")
async def admin_review_stats(admin: dict = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count()).select_from(RoundReview))).scalar() or 0
    by_label = {}
    for label in ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]:
        c = (await db.execute(
            select(func.count()).select_from(RoundReview).where(RoundReview.outcome_label == label)
        )).scalar() or 0
        by_label[label] = c
    return {"total_reviews": total, "by_outcome": by_label, "note": "User-submitted, unverified"}


@router.get("/admin/reviews")
async def admin_list_reviews(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
):
    rows = (await db.execute(
        select(RoundReview).order_by(RoundReview.created_at.desc()).offset(offset).limit(limit)
    )).scalars().all()
    return {"reviews": [r.to_dict() for r in rows]}


@router.get("/admin/reviews/{review_id}")
async def admin_get_review(
    review_id: int,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    r = (await db.execute(select(RoundReview).where(RoundReview.id == review_id))).scalar_one_or_none()
    if not r:
        raise HTTPException(404, "Review not found")
    return r.to_dict()


@router.patch("/admin/reviews/{review_id}")
async def admin_update_review(
    review_id: int,
    body: AdminReviewAction,
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    r = (await db.execute(select(RoundReview).where(RoundReview.id == review_id))).scalar_one_or_none()
    if not r:
        raise HTTPException(404, "Review not found")
    if body.admin_notes is not None:
        r.admin_notes = body.admin_notes
    if body.admin_verified is not None:
        r.admin_verified = body.admin_verified
        if body.admin_verified:
            r.verified_at = datetime.utcnow()
    if body.admin_flagged is not None:
        r.admin_flagged = body.admin_flagged
    await db.flush()
    return r.to_dict()


@router.get("/admin/performance")
async def admin_performance(admin: dict = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    total_preds = (await db.execute(select(func.count()).select_from(Prediction))).scalar() or 0
    total_reviews = (await db.execute(select(func.count()).select_from(RoundReview))).scalar() or 0
    by_label = {}
    for label in ["4/4", "3/4", "2/4", "1/4", "0/4", "abandoned", "unknown"]:
        c = (await db.execute(
            select(func.count()).select_from(RoundReview).where(RoundReview.outcome_label == label)
        )).scalar() or 0
        by_label[label] = c
    total_payments = (await db.execute(
        select(func.count()).select_from(Payment).where(Payment.status == "success")
    )).scalar() or 0
    total_guests = (await db.execute(select(func.count()).select_from(User))).scalar() or 0
    return {
        "total_predictions": total_preds,
        "total_reviews": total_reviews,
        "by_outcome": by_label,
        "successful_payments": total_payments,
        "guest_sessions": total_guests,
        "note": "Review outcomes are user-submitted and unverified.",
    }


@router.post("/admin/cleanup-expired")
async def cleanup_expired(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    hours = await ss.get_retention_hours(db)
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        delete(Prediction).where(
            Prediction.expires_at.isnot(None),
            Prediction.expires_at < cutoff,
        )
    )
    return {"deleted_predictions": result.rowcount, "retention_hours": hours}


@router.get("/admin/users")
async def admin_users(admin: dict = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(
        select(User).order_by(User.created_at.desc()).limit(100)
    )).scalars().all()
    return {
        "guests": [
            {
                "id": u.id,
                "display_name": u.display_name,
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "free_used": u.free_predictions_used,
                "last_seen": u.last_seen_at.isoformat() if u.last_seen_at else None,
                "ip": u.registration_ip,
            }
            for u in rows
        ]
    }


@router.get("/admin/audit-logs")
async def admin_audit_logs(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
):
    rows = (await db.execute(
        select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(limit)
    )).scalars().all()
    return {
        "logs": [
            {
                "id": l.id,
                "created_at": l.created_at.isoformat() if l.created_at else None,
                "action": l.action,
                "details": l.details_json,
                "ip": l.ip_address,
            }
            for l in rows
        ]
    }


@router.get("/admin/payments")
async def admin_payments(
    admin: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    limit: int = 50,
):
    rows = (await db.execute(
        select(Payment).order_by(Payment.created_at.desc()).limit(limit)
    )).scalars().all()
    return {"payments": [p.to_dict() for p in rows]}
