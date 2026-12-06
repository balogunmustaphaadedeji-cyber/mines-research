from datetime import datetime
from typing import Any, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import get_settings
from app.models.settings import AppSetting, PaymentMethod, AlgorithmVersion, AdminAuditLog

cfg = get_settings()

DEFAULTS: Dict[str, Any] = {
    "price_per_round_kobo": cfg.DEFAULT_PRICE_PER_ROUND_KOBO,
    "price_per_round_naira": cfg.DEFAULT_PRICE_PER_ROUND_NAIRA,
    "free_predictions_per_account": cfg.DEFAULT_FREE_PREDICTIONS,
    "history_retention_hours": cfg.DEFAULT_HISTORY_RETENTION_HOURS,
    "payments_enabled": cfg.PAYMENTS_ENABLED,
    "prediction_enabled": True,
    "maintenance_mode": False,
    "announcement": "",
    "active_algorithm_version": "exhaustive-v1",
    "bank_transfer_instructions": (
        "Transfer the exact amount to the account below and submit your transaction reference.\n"
        "Bank: [Configure in Admin Settings]\n"
        "Account Name: [Configure]\n"
        "Account Number: [Configure]"
    ),
}


async def get_setting(db: AsyncSession, key: str, default: Any = None) -> Any:
    row = (await db.execute(select(AppSetting).where(AppSetting.key == key))).scalar_one_or_none()
    if row and row.value_json is not None:
        return row.value_json.get("value", default if default is not None else DEFAULTS.get(key))
    return default if default is not None else DEFAULTS.get(key)


async def get_all_settings(db: AsyncSession) -> Dict[str, Any]:
    result = dict(DEFAULTS)
    rows = (await db.execute(select(AppSetting))).scalars().all()
    for row in rows:
        if row.value_json and "value" in row.value_json:
            result[row.key] = row.value_json["value"]
    return result


async def set_setting(db: AsyncSession, key: str, value: Any, admin_id: Optional[int] = None) -> AppSetting:
    row = (await db.execute(select(AppSetting).where(AppSetting.key == key))).scalar_one_or_none()
    if row:
        row.value_json = {"value": value}
        row.updated_at = datetime.utcnow()
        row.updated_by = admin_id
    else:
        row = AppSetting(key=key, value_json={"value": value}, updated_by=admin_id)
        db.add(row)
    await db.flush()
    return row


async def log_admin_action(
    db: AsyncSession,
    admin_id: int,
    action: str,
    target_type: Optional[str] = None,
    target_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip: Optional[str] = None,
):
    entry = AdminAuditLog(
        admin_id=admin_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details_json=details or {},
        ip_address=ip,
    )
    db.add(entry)
    await db.flush()
    return entry


async def get_price_kobo(db: AsyncSession) -> int:
    return int(await get_setting(db, "price_per_round_kobo", cfg.DEFAULT_PRICE_PER_ROUND_KOBO))


async def get_free_allowance(db: AsyncSession) -> int:
    return int(await get_setting(db, "free_predictions_per_account", cfg.DEFAULT_FREE_PREDICTIONS))


async def get_retention_hours(db: AsyncSession) -> int:
    return int(await get_setting(db, "history_retention_hours", cfg.DEFAULT_HISTORY_RETENTION_HOURS))


async def ensure_default_payment_methods(db: AsyncSession):
    existing = (await db.execute(select(PaymentMethod))).scalars().all()
    if existing:
        return
    for m in [
        PaymentMethod(code="paystack", name="Paystack (Card / Transfer / USSD)", enabled=True, sort_order=1),
        PaymentMethod(
            code="bank_transfer",
            name="Direct Bank Transfer",
            enabled=True,
            instructions=DEFAULTS["bank_transfer_instructions"],
            sort_order=2,
        ),
    ]:
        db.add(m)
    await db.flush()


async def ensure_default_algorithm(db: AsyncSession):
    existing = (await db.execute(select(AlgorithmVersion))).scalars().all()
    if existing:
        return
    db.add(AlgorithmVersion(
        version="exhaustive-v1",
        description="Exhaustive ranking of 12,650 combinations for 3-mine / 4-candidate configuration.",
        is_active=True,
        is_disabled=False,
        math_notes="Experimental. Not a verified winning system.",
    ))
    await db.flush()
