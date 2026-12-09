# app/routes/interviews.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.interview_list_schema import InterviewListResponse
from app.services.interview_list_service import interview_list_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/interviews", tags=["Interviews"])

# GET /api/interviews  ← college admin only
# Flattened, student-level list backing the new "Interviews" nav page:
# student name, department, domain, type, difficulty, date, time, status —
# one row per enrolled student per scheduled interview.
@router.get("", response_model=InterviewListResponse)
async def list_interviews(
    status: str | None = Query(None),
    domain_id: uuid.UUID | None = Query(None),
    department_id: uuid.UUID | None = Query(None),
    search: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),   # 🔒 JWT
):
    return await interview_list_service.list_interviews(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        status=status,
        domain_id=domain_id,
        department_id=department_id,
        search=search,
        skip=skip,
        limit=limit,
    )