"""Tests for pay-per-round entitlement calculations."""
from app.services.access import entitlement_summary


def test_new_user_has_one_free_prediction():
    data = entitlement_summary(free_predictions_used=0, free_allowance=1, unused_credits=0)
    assert data["free_predictions_remaining"] == 1
    assert data["plan"] == "free_available"


def test_free_prediction_used_without_credit_requires_payment():
    data = entitlement_summary(free_predictions_used=1, free_allowance=1, unused_credits=0)
    assert data["free_predictions_remaining"] == 0
    assert data["plan"] == "needs_payment"


def test_successful_payment_is_one_available_credit():
    data = entitlement_summary(free_predictions_used=1, free_allowance=1, unused_credits=1)
    assert data["unused_payment_credits"] == 1
    assert data["plan"] == "credit_available"


def test_admin_configured_free_allowance_is_respected():
    data = entitlement_summary(free_predictions_used=1, free_allowance=3, unused_credits=0)
    assert data["free_predictions_remaining"] == 2
    assert data["plan"] == "free_available"
