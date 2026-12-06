import hashlib
import hmac

import pytest

from app.services.paystack import validate_success_payload, verify_webhook_signature


def valid_payload():
    return {
        "status": "success",
        "reference": "mr_round_7_abcd1234",
        "amount": 10000,
        "currency": "NGN",
        "metadata": {"user_id": 7, "payment_id": 12},
    }


def validate(payload):
    return validate_success_payload(
        payload,
        expected_reference="mr_round_7_abcd1234",
        expected_amount_kobo=10000,
        expected_currency="NGN",
        expected_user_id=7,
        expected_payment_id=12,
    )


def test_valid_paystack_payload():
    validate(valid_payload())


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("reference", "wrong-reference", "reference mismatch"),
        ("amount", 100, "amount mismatch"),
        ("currency", "USD", "currency mismatch"),
        ("status", "pending", "not successful"),
    ],
)
def test_rejects_mismatched_paystack_payload(field, value, message):
    payload = valid_payload()
    payload[field] = value
    with pytest.raises(ValueError, match=message):
        validate(payload)


def test_rejects_wrong_customer_metadata():
    payload = valid_payload()
    payload["metadata"]["user_id"] = 999
    with pytest.raises(ValueError, match="customer mismatch"):
        validate(payload)


def test_rejects_wrong_payment_metadata():
    payload = valid_payload()
    payload["metadata"]["payment_id"] = 999
    with pytest.raises(ValueError, match="record mismatch"):
        validate(payload)


def test_webhook_signature():
    secret = "test-secret"
    body = b'{"event":"charge.success"}'
    signature = hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()
    # Set the module settings secret for a deterministic unit test.
    from app.services import paystack
    old_webhook = paystack.settings.PAYSTACK_WEBHOOK_SECRET
    old_secret = paystack.settings.PAYSTACK_SECRET_KEY
    try:
        paystack.settings.PAYSTACK_WEBHOOK_SECRET = secret
        paystack.settings.PAYSTACK_SECRET_KEY = ""
        assert verify_webhook_signature(body, signature)
        assert not verify_webhook_signature(body, "invalid")
    finally:
        paystack.settings.PAYSTACK_WEBHOOK_SECRET = old_webhook
        paystack.settings.PAYSTACK_SECRET_KEY = old_secret
