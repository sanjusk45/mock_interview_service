# app/routes/student_dashboard.py
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.student_dashboard_schema import StudentDashboardOverviewResponse
from app.services.student_dashboard_service import student_dashboard_service
from app.dependencies.auth_dependencies import require_student

router = APIRouter(prefix="/student-dashboard", tags=["Student Dashboard"])

# GET /api/student-dashboard/overview  ← student only
# No query params — scope comes from the JWT (current_user["sub"] is the
# student_id for a STUDENT token, same pattern results.getMyResults already
# uses). Replaces the client-side useMemo aggregation in
# /student/dashboard: count, avg score, best domain (real name now, not a
# truncated UUID), recent interviews, and the performance trend.
@router.get("/overview", response_model=StudentDashboardOverviewResponse)
async def get_student_dashboard_overview(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),         # 🔒 JWT
):
    student_id = uuid.UUID(current_user["sub"])
    return await student_dashboard_service.get_overview(db, student_id=student_id)