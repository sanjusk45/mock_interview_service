# app/routes/result.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.result_schema import (
    ResultSubmitRequest,
    ResultResponse,
    ResultListResponse,
)
from app.services.result_service import result_service
from app.dependencies.auth_dependencies import require_college_admin, require_student

router = APIRouter(prefix="/results", tags=["Results"])

# POST /api/results  ← AI agent submits result after interview
@router.post("", response_model=ResultResponse, status_code=201)
async def submit_result(
    data: ResultSubmitRequest,
    db: AsyncSession = Depends(get_db),
):
    return await result_service.submit(db, data)

# GET /api/results  ← college admin: all results in their college
@router.get("", response_model=ResultListResponse)
async def list_results(
    schedule_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await result_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        schedule_id=schedule_id,
        skip=skip,
        limit=limit,
    )

# GET /api/results/me  ← student: my own results
@router.get("/me", response_model=ResultListResponse)
async def get_my_results(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),          # 🔒 JWT
):
    return await result_service.get_my_results(
        db,
        student_id=uuid.UUID(current_user["sub"]),
        skip=skip,
        limit=limit,
    )

# GET /api/results/{result_id}  ← college admin: full detail incl. per-question answers
@router.get("/{result_id}")
async def get_result(
    result_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await result_service.get_by_id(db, result_id, college_id=uuid.UUID(current_user["sub"]))