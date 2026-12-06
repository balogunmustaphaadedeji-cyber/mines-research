"""Access-control logic tests without full FastAPI stack."""
from datetime import datetime, timedelta


def user_can_analyse_logic(free_used, sub_active, sub_expires, suspended=False):
    if suspended:
        return False, "Account suspended"
    now = datetime.utcnow()
    if sub_active and sub_expires and sub_expires > now:
        return True, "paid"
    if not free_used:
        return True, "free"
    return False, "Free access already used."


def test_free_available():
    ok, reason = user_can_analyse_logic(False, False, None)
    assert ok and reason == "free"


def test_free_exhausted():
    ok, reason = user_can_analyse_logic(True, False, None)
    assert not ok


def test_paid_active():
    ok, reason = user_can_analyse_logic(True, True, datetime.utcnow() + timedelta(hours=2))
    assert ok and reason == "paid"


def test_paid_expired():
    ok, reason = user_can_analyse_logic(True, True, datetime.utcnow() - timedelta(hours=1))
    assert not ok


def test_suspended():
    ok, _ = user_can_analyse_logic(False, True, datetime.utcnow() + timedelta(hours=1), suspended=True)
    assert not ok
