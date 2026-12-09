# app/routes/college_dashboard.py
import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.college_dashboard_schema import CollegeDashboardOverviewResponse
from app.services.college_dashboard_service import college_dashboard_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/college-dashboard", tags=["College Dashboard"])

# GET /api/college-dashboard/overview  ← college admin only
# No query params — college scope comes from the JWT (current_user["sub"]
# is the college_id for a COLLEGE_ADMIN token, same pattern college.py's
# /colleges/me route already uses). Powers every section of
# /college-admin/dashboard: the 4 stat cards, students-by-branch chart,
# top performers, today's interviews, the weekly donut, and active domains.
@router.get("/overview", response_model=CollegeDashboardOverviewResponse)
async def get_college_dashboard_overview(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),   # 🔒 JWT
):
    college_id = uuid.UUID(current_user["sub"])
    return await college_dashboard_service.get_overview(db, college_id=college_id)