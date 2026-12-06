from app.services.prediction_engine import (
    generate_all_four_tile_combinations, TOTAL_COMBINATIONS, CANDIDATE_COUNT,
    validate_previous_mines, run_exhaustive_prediction, PredictionInput,
    MINE_COUNT,
)


def test_combination_count():
    combos = generate_all_four_tile_combinations()
    assert len(combos) == TOTAL_COMBINATIONS == 12650
    assert len(set(combos)) == 12650
    assert all(len(c) == 4 for c in combos)
    assert all(len(set(c)) == 4 for c in combos)


def test_validate_mines():
    assert validate_previous_mines([1, 5, 25]) == [1, 5, 25]
    try:
        validate_previous_mines([1, 1, 2])
        assert False
    except ValueError:
        pass


def test_prediction_returns_exactly_four():
    inp = PredictionInput(
        previous_mines=[3, 7, 12],
        client_seed="test-client-seed-abc",
        server_seed=None,
        seed_status="hidden",
        nonce="0",
    )
    result = run_exhaustive_prediction(inp)
    assert len(result["candidates"]) == CANDIDATE_COUNT
    assert len(set(result["candidates"])) == CANDIDATE_COUNT
    assert all(1 <= p <= 25 for p in result["candidates"])
    assert result["config"]["combinations_evaluated"] == 12650
    assert result["operations"] == 12650
    assert result["reliability"] in ("LOW", "EXPERIMENTAL")


def test_deterministic_ranking():
    inp = PredictionInput(
        previous_mines=[1, 2, 3],
        client_seed="same-seed",
        seed_status="hidden",
    )
    a = run_exhaustive_prediction(inp)
    b = run_exhaustive_prediction(inp)
    assert a["candidates"] == b["candidates"]
    assert a["combination_score"] == b["combination_score"]


def test_with_server_seed():
    inp = PredictionInput(
        previous_mines=[4, 8, 15],
        client_seed="client",
        server_seed="serverseed123",
        seed_status="revealed",
    )
    result = run_exhaustive_prediction(inp)
    assert result["seed_processing"]["sha512_hash"]
    assert len(result["candidates"]) == 4
