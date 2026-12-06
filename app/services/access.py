"""Pure pay-per-round entitlement helpers shared by API and tests."""


def entitlement_summary(free_predictions_used: int, free_allowance: int, unused_credits: int) -> dict:
    free_remaining = max(0, int(free_allowance) - int(free_predictions_used or 0))
    if free_remaining > 0:
        plan = "free_available"
    elif int(unused_credits or 0) > 0:
        plan = "credit_available"
    else:
        plan = "needs_payment"
    return {
        "free_predictions_remaining": free_remaining,
        "free_access_used": free_remaining <= 0,
        "unused_payment_credits": int(unused_credits or 0),
        "plan": plan,
    }
