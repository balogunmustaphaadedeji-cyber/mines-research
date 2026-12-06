"""Documented Spribe/SportyBet hash steps + configurable combination methods."""
from __future__ import annotations
import hashlib
from typing import Optional


def combine_seeds(server_seed: str, client_seed: str, method: str = "direct", nonce: Optional[str] = None) -> str:
    method = (method or "direct").lower().strip()
    n = nonce if nonce is not None else ""
    if method == "direct":
        return server_seed + client_seed
    if method == "dash":
        return f"{server_seed}-{client_seed}"
    if method == "underscore":
        return f"{server_seed}_{client_seed}"
    if method == "colon":
        return f"{server_seed}:{client_seed}"
    if method == "server_client_nonce":
        return f"{server_seed}{client_seed}{n}"
    if method == "client_server":
        return client_seed + server_seed
    if method == "server_colon_client_colon_nonce":
        return f"{server_seed}:{client_seed}:{n}"
    try:
        return method.format(server=server_seed, client=client_seed, nonce=n)
    except Exception:
        return server_seed + client_seed


def compute_sha512(combined: str) -> str:
    return hashlib.sha512(combined.encode("utf-8")).hexdigest()


def hex_to_decimal(hash_hex: str) -> int:
    return int(hash_hex, 16)


def verify_hash(calculated: str, supplied: Optional[str]) -> str:
    if not supplied or not str(supplied).strip():
        return "NOT_CHECKED"
    if calculated.lower().strip() == supplied.lower().strip():
        return "MATCH"
    return "NO_MATCH"


def analyse_seeds(
    server_seed: str,
    client_seed: str,
    combination_method: str = "direct",
    supplied_hash: Optional[str] = None,
    nonce: Optional[str] = None,
) -> dict:
    if not server_seed or not client_seed:
        raise ValueError("server_seed and client_seed are required")
    combined = combine_seeds(server_seed, client_seed, combination_method, nonce)
    sha512 = compute_sha512(combined)
    decimal = hex_to_decimal(sha512)
    verification = verify_hash(sha512, supplied_hash)
    explanation = None
    if verification == "NO_MATCH":
        explanation = (
            "Calculated SHA-512 does not match the supplied hash. "
            "Possible causes: different combination method, nonce, encoding, or wrong hash pasted."
        )
    return {
        "server_seed": server_seed,
        "client_seed": client_seed,
        "nonce": nonce,
        "combined_string": combined,
        "combination_method": combination_method,
        "sha512_hash": sha512,
        "decimal_value": str(decimal),
        "supplied_hash": supplied_hash,
        "hash_verification": verification,
        "hash_mismatch_explanation": explanation,
    }
