"""Paystack integration – server-side only. Secrets from environment."""
from __future__ import annotations
import hashlib
import hmac
import uuid
from typing import Optional, Tuple
import httpx
from app.core.config import get_settings

settings = get_settings()


def payments_ready() -> Tuple[bool, str]:
    if not settings.PAYMENTS_ENABLED:
        return False, "Payments disabled. Set PAYMENTS_ENABLED=true after configuring keys."
    if not settings.PAYSTACK_SECRET_KEY:
        return False, "PAYSTACK_SECRET_KEY not configured."
    if settings.PAYSTACK_MODE == "live" and settings.PAYSTACK_SECRET_KEY.startswith("sk_test_"):
        return False, "Live mode requires a live secret key."
    return True, "ok"


def new_reference(user_id: int, purpose: str = "round") -> str:
    return f"mr_{purpose}_{user_id}_{uuid.uuid4().hex[:14]}"


async def initialize_transaction(
    email: str,
    amount_kobo: int,
    reference: str,
    callback_url: str,
    metadata: Optional[dict] = None,
) -> dict:
    ready, msg = payments_ready()
    if not ready:
        raise RuntimeError(msg)
    headers = {
        "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "email": email,
        "amount": amount_kobo,
        "currency": settings.CURRENCY,
        "reference": reference,
        "callback_url": callback_url,
        "metadata": metadata or {},
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(
            f"{settings.PAYSTACK_BASE_URL}/transaction/initialize",
            json=body,
            headers=headers,
        )
        data = r.json()
        if r.status_code >= 400 or not data.get("status"):
            raise RuntimeError(data.get("message") or "Paystack initialize failed")
        return data["data"]


async def verify_transaction(reference: str) -> dict:
    ready, msg = payments_ready()
    if not ready:
        raise RuntimeError(msg)
    headers = {"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            f"{settings.PAYSTACK_BASE_URL}/transaction/verify/{reference}",
            headers=headers,
        )
        data = r.json()
        if r.status_code >= 400 or not data.get("status"):
            raise RuntimeError(data.get("message") or "Paystack verify failed")
        return data["data"]


def verify_webhook_signature(body: bytes, signature: Optional[str]) -> bool:
    """HMAC SHA512 of body with secret key (Paystack standard)."""
    secret = settings.PAYSTACK_WEBHOOK_SECRET or settings.PAYSTACK_SECRET_KEY
    if not secret or not signature:
        return False
    computed = hmac.new(secret.encode("utf-8"), body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(computed, signature)
