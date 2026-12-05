from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
import csv
import io

from app.core.database import get_db
from app.models.round import Round
from app.api.schemas import ResearchRequest, CalculateRequest
from app.services.hash_engine import analyse_seeds
from app.services.board_engine import run_all_candidates, list_algorithms

router = APIRouter()


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "Mines Research API",
        "board_algorithm_status": "NO_VERIFIED_ALGORITHM",
        "message": "Spribe does not publish the exact SHA-512 → mine-position mapping.",
    }


@router.get("/algorithms")
async def algorithms():
    return {
        "algorithms": list_algorithms(),
        "global_status": "NO_VERIFIED_ALGORITHM",
        "note": "All candidates remain UNVERIFIED until proven on multiple independent completed rounds.",
    }


@router.post("/calculate")
async def calculate(req: CalculateRequest):
    try:
        return analyse_seeds(
            req.server_seed, req.client_seed, req.combination_method,
            req.supplied_hash, req.nonce,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/research")
async def research(req: ResearchRequest, db: AsyncSession = Depends(get_db)):
    """Full research pipeline: hash + all candidate algorithms + optional compare/save."""
    try:
        hash_result = analyse_seeds(
            req.server_seed, req.client_seed, req.combination_method,
            req.supplied_hash, req.nonce,
        )
        board = run_all_candidates(
            hash_result["sha512_hash"],
            hash_result["decimal_value"],
            req.mine_count,
            req.actual_mine_positions,
        )
        response = {
            **hash_result,
            "mine_count": req.mine_count,
            "actual_mine_positions": req.actual_mine_positions,
            "board": board,
        }

        if req.save:
            obj = Round(
                server_seed=req.server_seed,
                client_seed=req.client_seed,
                nonce=req.nonce,
                combined_string=hash_result["combined_string"],
                combination_method=req.combination_method,
                sha512_hash=hash_result["sha512_hash"],
                decimal_value=hash_result["decimal_value"],
                supplied_hash=req.supplied_hash,
                hash_verification=hash_result["hash_verification"],
                mine_count=req.mine_count,
                notes=req.notes,
                actual_mine_positions=req.actual_mine_positions,
                candidate_results=board,
                best_match_algorithm=board.get("best_match_algorithm"),
                any_exact_match=board.get("any_exact_match", False),
            )
            db.add(obj)
            await db.flush()
            response["saved_round_id"] = obj.id

        return response
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/rounds")
async def list_rounds(skip: int = 0, limit: int = 100, search: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    q = select(Round).order_by(Round.created_at.desc()).offset(skip).limit(limit)
    if search:
        like = f"%{search}%"
        q = q.where(
            (Round.server_seed.ilike(like)) |
            (Round.client_seed.ilike(like)) |
            (Round.notes.ilike(like))
        )
    rows = (await db.execute(q)).scalars().all()
    return [r.to_dict() for r in rows]


@router.get("/rounds/{round_id}")
async def get_round(round_id: int, db: AsyncSession = Depends(get_db)):
    obj = (await db.execute(select(Round).where(Round.id == round_id))).scalar_one_or_none()
    if not obj:
        raise HTTPException(404, "Round not found")
    return obj.to_dict()


@router.delete("/rounds/{round_id}")
async def delete_round(round_id: int, db: AsyncSession = Depends(get_db)):
    obj = (await db.execute(select(Round).where(Round.id == round_id))).scalar_one_or_none()
    if not obj:
        raise HTTPException(404, "Round not found")
    await db.delete(obj)
    return {"status": "deleted", "id": round_id}


@router.get("/statistics")
async def statistics(db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count(Round.id))) or 0
    hash_match = await db.scalar(select(func.count(Round.id)).where(Round.hash_verification == "MATCH")) or 0
    exact = await db.scalar(select(func.count(Round.id)).where(Round.any_exact_match == True)) or 0  # noqa: E712
    return {
        "total_rounds": total,
        "hash_matches": hash_match,
        "rounds_with_exact_candidate_match": exact,
        "global_board_status": "NO_VERIFIED_ALGORITHM",
        "note": "Exact candidate matches on individual rounds do NOT verify an algorithm. Multiple independent rounds required.",
    }


@router.get("/rounds/export/csv")
async def export_csv(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(Round).order_by(Round.id))).scalars().all()
    output = io.StringIO()
    w = csv.writer(output)
    w.writerow([
        "id", "created_at", "server_seed", "client_seed", "nonce", "combination_method",
        "sha512_hash", "decimal_value", "hash_verification", "mine_count",
        "actual_mine_positions", "any_exact_match", "best_match_algorithm", "notes",
    ])
    for r in rows:
        w.writerow([
            r.id, r.created_at, r.server_seed, r.client_seed, r.nonce, r.combination_method,
            r.sha512_hash, r.decimal_value, r.hash_verification, r.mine_count,
            r.actual_mine_positions, r.any_exact_match, r.best_match_algorithm, r.notes,
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=mines_research_export.csv"},
    )
