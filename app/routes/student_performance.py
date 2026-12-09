# app/routes/student_performance.py
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.student_performance_schema import StudentPerformanceOverviewResponse
from app.services.student_performance_service import student_performance_service
from app.dependencies.auth_dependencies import require_student

router = APIRouter(prefix="/student-performance", tags=["Student Performance"])

# GET /api/student-performance/overview  ← student only
# Scoped by JWT (current_user["sub"] = student_id), same pattern as
# student-dashboard. This is a separate read model from
# student_dashboard_service on purpose — the /student/analytics page needs
# a different shape (growth via first/second-half split, every domain in
# the skill breakdown, active-day count) than the dashboard's "recent +
# best domain" summary, so keeping them separate avoids overloading one
# endpoint with fields only one page uses.
@router.get("/overview", response_model=StudentPerformanceOverviewResponse)
async def get_student_performance_overview(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_student),         # 🔒 JWT
):
    student_id = uuid.UUID(current_user["sub"])
    return await student_performance_service.get_overview(db, student_id=student_id)