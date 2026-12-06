"""
Next-game prediction engine for SportyBet/Spribe Mines research.

FIXED CONFIGURATION
- Board: 5×5 (positions 1–25)
- Mines: exactly 3
- Output: exactly 4 candidate "safe" positions

IMPORTANT SCIENTIFIC LIMITS
- Spribe does not publish the SHA-512 → mine-position mapping.
- A SHA-256 commitment does NOT reveal the server seed (one-way hash).
- Without the revealed server seed, deterministic reconstruction of the next
  board is not possible with published information.
- Ranking all C(25,4)=12,650 four-tile combinations is a search method.
  If inputs provide no distinguishing signal, rankings have no advantage
  over random selection of 4 tiles from 22 non-previous-mine cells.

This module implements exhaustive combination evaluation, seed processing,
and experimental scoring. It does NOT claim guaranteed safe tiles.
"""
from __future__ import annotations

import hashlib
import itertools
import time
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any, Tuple

from app.services.hash_engine import combine_seeds, compute_sha512, hex_to_decimal
from app.services.board_engine import run_all_candidates

# --- Fixed game configuration ---
GRID_SIZE = 25
MINE_COUNT = 3
CANDIDATE_COUNT = 4
ALL_POSITIONS = list(range(1, GRID_SIZE + 1))
TOTAL_COMBINATIONS = 12650  # C(25,4)

ALGORITHM_VERSION = "pred-v1.0-exhaustive-c25-4"


@dataclass
class PredictionInput:
    previous_mines: List[int]
    client_seed: str
    server_seed: Optional[str] = None
    server_seed_hash: Optional[str] = None  # SHA-256 commitment
    seed_status: str = "unknown"  # hidden | revealed | unknown
    nonce: Optional[str] = None
    combination_method: str = "direct"


def validate_previous_mines(mines: List[int]) -> List[int]:
    if len(mines) != MINE_COUNT:
        raise ValueError(f"Exactly {MINE_COUNT} previous mine positions required")
    cleaned = []
    for m in mines:
        m = int(m)
        if m < 1 or m > GRID_SIZE:
            raise ValueError(f"Position {m} out of range 1–{GRID_SIZE}")
        cleaned.append(m)
    if len(set(cleaned)) != MINE_COUNT:
        raise ValueError("Previous mine positions must be unique")
    return sorted(cleaned)


def generate_all_four_tile_combinations() -> List[Tuple[int, ...]]:
    """Generate all C(25,4)=12,650 unique 4-tile combinations (1-based, sorted)."""
    return list(itertools.combinations(ALL_POSITIONS, CANDIDATE_COUNT))


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def process_seeds(inp: PredictionInput) -> Dict[str, Any]:
    """Documented seed processing. Never treats a commitment as a revealed seed."""
    result = {
        "client_seed": inp.client_seed,
        "nonce": inp.nonce,
        "seed_status": inp.seed_status,
        "server_seed_available": bool(inp.server_seed),
        "server_seed_hash_supplied": bool(inp.server_seed_hash),
        "combination_method": inp.combination_method,
        "sha512_hash": None,
        "decimal_value": None,
        "combined_string": None,
        "commitment_check": None,
        "deterministic_reconstruction_possible": False,
        "notes": [],
    }

    if inp.server_seed and inp.server_seed_hash:
        calc = sha256_hex(inp.server_seed)
        match = calc.lower() == inp.server_seed_hash.lower().strip()
        result["commitment_check"] = "MATCH" if match else "NO_MATCH"
        if not match:
            result["notes"].append(
                "Supplied server seed does not hash to the supplied SHA-256 commitment."
            )

    if inp.server_seed:
        combined = combine_seeds(
            inp.server_seed, inp.client_seed, inp.combination_method, inp.nonce
        )
        sha = compute_sha512(combined)
        result["combined_string"] = combined
        result["sha512_hash"] = sha
        result["decimal_value"] = str(hex_to_decimal(sha))
        # Reconstruction still uses UNVERIFIED candidates — Spribe mapping unpublished
        result["deterministic_reconstruction_possible"] = False
        result["notes"].append(
            "Server seed present: SHA-512 computed. Board mapping remains UNVERIFIED "
            "(Spribe does not publish position extraction)."
        )
    else:
        result["notes"].append(
            "Server seed not available. SHA-256 commitment alone cannot recover the seed. "
            "Deterministic next-board reconstruction is not possible with published information."
        )
        # Experimental: hash client seed (+nonce) only for feature extraction
        material = inp.client_seed + (inp.nonce or "")
        result["client_only_sha512"] = compute_sha512(material)
        result["client_only_decimal"] = str(hex_to_decimal(result["client_only_sha512"]))

    return result


def _tile_features_from_hash(hash_hex: str) -> Dict[int, float]:
    """Experimental: map hash bytes to per-tile feature scores in [0,1). Not a verified RNG map."""
    data = bytes.fromhex(hash_hex)
    scores = {}
    for pos in ALL_POSITIONS:
        # Mix position with successive bytes
        i = ((pos - 1) * 4) % max(len(data) - 3, 1)
        val = int.from_bytes(data[i : i + 4], "big") if len(data) >= 4 else int(hash_hex[:8], 16)
        scores[pos] = (val % 10_000_003) / 10_000_003.0
    return scores


def score_combination(
    combo: Tuple[int, ...],
    previous_mines: List[int],
    tile_features: Dict[int, float],
    reconstructed_safe: Optional[set] = None,
) -> Dict[str, Any]:
    """
    Score a 4-tile combination.
    Higher = preferred by the experimental model (not proven safety probability).
    """
    prev = set(previous_mines)
    # Penalize overlap with previous mines (previous game independent of next if seeds rotate,
    # but users often want avoidance of last pattern as a weak heuristic)
    overlap_prev = len(set(combo) & prev)
    feature_sum = sum(tile_features.get(t, 0.5) for t in combo)
    feature_mean = feature_sum / CANDIDATE_COUNT

    recon_bonus = 0.0
    if reconstructed_safe is not None:
        # How many of the 4 are inside the UNVERIFIED reconstructed safe set
        in_safe = len(set(combo) & reconstructed_safe)
        recon_bonus = in_safe / CANDIDATE_COUNT

    # Composite experimental score (weights are research choices, not verified optimality)
    score = (
        feature_mean * 1.0
        + recon_bonus * 2.0
        - overlap_prev * 0.5
    )

    return {
        "positions": list(combo),
        "score": round(score, 8),
        "feature_mean": round(feature_mean, 8),
        "overlap_previous_mines": overlap_prev,
        "recon_safe_fraction": round(recon_bonus, 4),
    }


def run_exhaustive_prediction(inp: PredictionInput) -> Dict[str, Any]:
    """
    Evaluate all C(25,4)=12,650 combinations and return the top-ranked 4 positions.
    Deterministic for identical inputs.
    """
    t0 = time.perf_counter()
    previous = validate_previous_mines(inp.previous_mines)
    seed_info = process_seeds(inp)

    # Feature source
    if seed_info.get("sha512_hash"):
        features = _tile_features_from_hash(seed_info["sha512_hash"])
        feature_source = "sha512_server_client"
    else:
        features = _tile_features_from_hash(seed_info["client_only_sha512"])
        feature_source = "sha512_client_only_experimental"

    reconstructed_safe = None
    reconstruction = None
    if seed_info.get("sha512_hash") and seed_info.get("decimal_value"):
        reconstruction = run_all_candidates(
            seed_info["sha512_hash"],
            seed_info["decimal_value"],
            MINE_COUNT,
            actual_mines=None,
        )
        # Use first candidate algo's safe set as experimental prior (UNVERIFIED)
        if reconstruction.get("candidates"):
            safe = reconstruction["candidates"][0].get("safe_positions") or []
            reconstructed_safe = set(safe)

    combos = generate_all_four_tile_combinations()
    assert len(combos) == TOTAL_COMBINATIONS

    scored = []
    ops = 0
    for combo in combos:
        s = score_combination(combo, previous, features, reconstructed_safe)
        scored.append(s)
        ops += 1

    # Deterministic sort: score desc, then positions ascending as tie-break
    scored.sort(key=lambda x: (-x["score"], x["positions"]))

    best = scored[0]
    top_n = scored[:10]

    elapsed = time.perf_counter() - t0

    # Reliability statement (honest)
    if not inp.server_seed:
        reliability = "LOW"
        reliability_note = (
            "Server seed hidden/unknown. Ranking uses client-seed-derived experimental features "
            "and previous-mine avoidance. This is not proven to outperform random selection of "
            "4 tiles among the 22 non-previous-mine positions. Do not treat results as guaranteed safe."
        )
    else:
        reliability = "EXPERIMENTAL"
        reliability_note = (
            "Server seed provided; SHA-512 computed. Position mapping remains UNVERIFIED for Spribe. "
            "Combination ranking is experimental. Historical out-of-sample testing is required before "
            "any claim of advantage over random."
        )

    return {
        "algorithm_version": ALGORITHM_VERSION,
        "config": {
            "grid_size": GRID_SIZE,
            "mine_count": MINE_COUNT,
            "candidate_count": CANDIDATE_COUNT,
            "combinations_evaluated": TOTAL_COMBINATIONS,
        },
        "input": {
            "previous_mines": previous,
            "client_seed": inp.client_seed,
            "seed_status": inp.seed_status,
            "server_seed_available": bool(inp.server_seed),
            "nonce": inp.nonce,
        },
        "seed_processing": seed_info,
        "feature_source": feature_source,
        "candidates": best["positions"],  # exactly 4
        "candidate_scores": {
            str(p): round(features.get(p, 0), 6) for p in best["positions"]
        },
        "combination_score": best["score"],
        "top_combinations": top_n,
        "operations": ops,
        "duration_seconds": round(elapsed, 4),
        "reliability": reliability,
        "reliability_note": reliability_note,
        "reconstruction_status": "UNVERIFIED" if reconstruction else "NOT_ATTEMPTED",
        "disclaimer": (
            "These four positions are the highest-scoring combination under the experimental "
            f"model {ALGORITHM_VERSION}. A high model score is not a probability of safety. "
            "SportyBet/Spribe does not publish the board-generation mapping. "
            "No guaranteed safe tiles."
        ),
    }


def random_baseline_success_rate() -> Dict[str, float]:
    """
    Analytical baseline: probability a random 4-subset is entirely safe
    given 3 mines on 25 tiles: C(22,4)/C(25,4).
    """
    from math import comb
    p_all_safe = comb(22, 4) / comb(25, 4)
    # Expected fraction of the 4 tiles that are safe if mines uniform
    # E[safe among 4] / 4 = (4 * 22/25) / 4 = 22/25
    return {
        "prob_all_four_safe_random": round(p_all_safe, 6),
        "expected_safe_fraction_per_tile": round(22 / 25, 6),
        "note": "Random baseline under uniform independent board assumption.",
    }
