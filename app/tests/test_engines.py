from app.services.hash_engine import combine_seeds, compute_sha512, analyse_seeds, verify_hash
from app.services.board_engine import run_all_candidates, list_algorithms


def test_combine_direct():
    assert combine_seeds("ab", "cd", "direct") == "abcd"


def test_combine_dash():
    assert combine_seeds("ab", "cd", "dash") == "ab-cd"


def test_sha512_empty():
    h = compute_sha512("")
    assert h.startswith("cf83e1357eefb8bd")
    assert len(h) == 128


def test_analyse_pipeline():
    r = analyse_seeds("server", "client", "direct")
    assert r["combined_string"] == "serverclient"
    assert len(r["sha512_hash"]) == 128
    assert r["decimal_value"].isdigit()
    assert r["hash_verification"] == "NOT_CHECKED"


def test_preserve_spaces():
    r = analyse_seeds("  a ", "b", "direct")
    assert r["combined_string"] == "  a b"


def test_verify():
    assert verify_hash("abc", "ABC") == "MATCH"
    assert verify_hash("abc", "x") == "NO_MATCH"
    assert verify_hash("abc", None) == "NOT_CHECKED"


def test_candidates_return_correct_count():
    r = analyse_seeds("s", "c", "direct")
    board = run_all_candidates(r["sha512_hash"], r["decimal_value"], 5)
    assert board["global_status"] == "NO_VERIFIED_ALGORITHM"
    for c in board["candidates"]:
        if c.get("status") != "ERROR":
            assert len(c["mine_positions"]) == 5
            assert all(1 <= p <= 25 for p in c["mine_positions"])


def test_exact_match_detection():
    r = analyse_seeds("s", "c", "direct")
    board = run_all_candidates(r["sha512_hash"], r["decimal_value"], 3)
    # Use first candidate's own output as "actual" → should match that algo
    first = board["candidates"][0]["mine_positions"]
    board2 = run_all_candidates(r["sha512_hash"], r["decimal_value"], 3, actual_mines=first)
    assert board2["any_exact_match"] is True
    matched = [c for c in board2["candidates"] if c.get("exact_match")]
    assert len(matched) >= 1


def test_list_algorithms():
    algos = list_algorithms()
    assert len(algos) >= 3
    assert all(a["status"] == "UNVERIFIED" for a in algos)
