import pytest
from pydantic import ValidationError
from app.api.schemas import ResearchRequest


def base_payload(**overrides):
    payload = {
        "server_seed": "server",
        "client_seed": "client",
        "mine_count": 3,
        "actual_mine_positions": [1, 7, 25],
    }
    payload.update(overrides)
    return payload


def test_valid_actual_positions_are_accepted():
    request = ResearchRequest(**base_payload())
    assert request.actual_mine_positions == [1, 7, 25]


@pytest.mark.parametrize("positions", [[1, 1, 3], [0, 2, 3], [1, 2, 26], [1, 2]])
def test_invalid_actual_positions_are_rejected(positions):
    with pytest.raises(ValidationError):
        ResearchRequest(**base_payload(actual_mine_positions=positions))
