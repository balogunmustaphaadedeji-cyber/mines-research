"""
Candidate tile-selection algorithms for Spribe/SportyBet Mines research.

ALL algorithms are UNVERIFIED hypotheses.
Spribe publishes SHA-512 → decimal but NOT the mapping to mine positions.
Never treat candidate output as confirmed safe/mine tiles.
"""
from __future__ import annotations
import hashlib
from typing import List, Dict, Any, Optional

GRID = 25
POSITIONS_1BASED = list(range(1, GRID + 1))


def _seq_4byte_mod(sha512_hex: str, mine_count: int) -> List[int]:
    data = bytes.fromhex(sha512_hex)
    remaining = list(range(GRID))
    mines = []
    cursor = 0
    for _ in range(mine_count):
        if cursor + 4 > len(data):
            data = data + hashlib.sha512(data).digest()
        val = int.from_bytes(data[cursor:cursor + 4], "big")
        cursor += 4
        idx = val % len(remaining)
        mines.append(remaining.pop(idx))
    return sorted(p + 1 for p in mines)


def _fisher_yates_sha512(sha512_hex: str, mine_count: int) -> List[int]:
    data = bytes.fromhex(sha512_hex)
    tiles = list(range(GRID))
    cursor = 0

    def next_u32():
        nonlocal cursor, data
        if cursor + 4 > len(data):
            data = data + hashlib.sha512(data).digest()
        v = int.from_bytes(data[cursor:cursor + 4], "big")
        cursor += 4
        return v

    for i in range(GRID - 1, 0, -1):
        j = next_u32() % (i + 1)
        tiles[i], tiles[j] = tiles[j], tiles[i]
    return sorted(p + 1 for p in tiles[:mine_count])


def _decimal_successive_mod(decimal_str: str, mine_count: int) -> List[int]:
    n = int(decimal_str)
    remaining = list(range(GRID))
    mines = []
    for _ in range(mine_count):
        if not remaining:
            break
        idx = n % len(remaining)
        mines.append(remaining.pop(idx))
        n //= max(len(remaining), 1)
    return sorted(p + 1 for p in mines)


def _chunk_mod(sha512_hex: str, mine_count: int, chunk_len: int = 8) -> List[int]:
    remaining = list(range(GRID))
    mines = []
    data = sha512_hex
    i = 0
    for _ in range(mine_count):
        chunk = data[i:i + chunk_len]
        if len(chunk) < chunk_len:
            chunk = (chunk + data)[:chunk_len]
        val = int(chunk, 16)
        idx = val % len(remaining)
        mines.append(remaining.pop(idx))
        i += chunk_len
    return sorted(p + 1 for p in mines)


CANDIDATES = {
    "seq_4byte_mod": {
        "name": "Sequential 4-byte modulo (UNVERIFIED)",
        "description": "Consume SHA-512 as 4-byte ints, mod remaining tiles. Research hypothesis only.",
        "needs": "sha512",
        "fn": lambda h, d, m: _seq_4byte_mod(h, m),
    },
    "fisher_yates_sha512": {
        "name": "Fisher-Yates from SHA-512 stream (UNVERIFIED)",
        "description": "Full Fisher-Yates driven by 32-bit values from SHA-512. Research hypothesis only.",
        "needs": "sha512",
        "fn": lambda h, d, m: _fisher_yates_sha512(h, m),
    },
    "decimal_mod": {
        "name": "Decimal successive modulo (UNVERIFIED)",
        "description": "Repeated mod of the full integer value. Research hypothesis only.",
        "needs": "decimal",
        "fn": lambda h, d, m: _decimal_successive_mod(d, m),
    },
    "chunk8_mod": {
        "name": "8-hex chunk modulo (UNVERIFIED)",
        "description": "Successive 8-hex-char chunks → mod remaining. Research hypothesis only.",
        "needs": "sha512",
        "fn": lambda h, d, m: _chunk_mod(h, m, 8),
    },
    "chunk13_mod": {
        "name": "13-hex chunk modulo (UNVERIFIED)",
        "description": "Successive 13-hex-char chunks (Aviator-style width). Research hypothesis only.",
        "needs": "sha512",
        "fn": lambda h, d, m: _chunk_mod(h, m, 13),
    },
}


def list_algorithms() -> List[Dict[str, Any]]:
    return [
        {"id": k, "name": v["name"], "description": v["description"], "status": "UNVERIFIED"}
        for k, v in CANDIDATES.items()
    ]


def run_all_candidates(
    sha512_hex: str,
    decimal_str: str,
    mine_count: int,
    actual_mines: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Run every candidate and optionally compare to actual positions."""
    actual_set = set(actual_mines) if actual_mines else None
    results = []
    any_exact = False
    best = None
    best_intersection = -1

    for algo_id, meta in CANDIDATES.items():
        try:
            predicted = meta["fn"](sha512_hex, decimal_str, mine_count)
            entry = {
                "algorithm_id": algo_id,
                "algorithm_name": meta["name"],
                "status": "UNVERIFIED",
                "mine_positions": predicted,
                "safe_positions": [p for p in POSITIONS_1BASED if p not in predicted],
            }
            if actual_set is not None:
                pred_set = set(predicted)
                exact = pred_set == actual_set
                inter = len(pred_set & actual_set)
                entry["exact_match"] = exact
                entry["intersection"] = inter
                entry["false_positives"] = sorted(pred_set - actual_set)
                entry["missed_mines"] = sorted(actual_set - pred_set)
                if exact:
                    any_exact = True
                if inter > best_intersection:
                    best_intersection = inter
                    best = algo_id
            results.append(entry)
        except Exception as e:
            results.append({
                "algorithm_id": algo_id,
                "algorithm_name": meta["name"],
                "status": "ERROR",
                "error": str(e),
                "mine_positions": [],
                "safe_positions": [],
            })

    return {
        "candidates": results,
        "any_exact_match": any_exact,
        "best_match_algorithm": best,
        "global_status": "NO_VERIFIED_ALGORITHM",
        "message": (
            "All results are UNVERIFIED research candidates. "
            "Spribe does not publish the SHA-512 → mine-position mapping. "
            "Do not treat any tile as confirmed safe."
        ),
        "pre_round_analysis": "PRE-ROUND ANALYSIS NOT POSSIBLE WITH AVAILABLE INFORMATION",
        "pre_round_reason": (
            "Server seed is revealed only after the round. "
            "The commitment hash alone cannot reconstruct the board."
        ),
    }
