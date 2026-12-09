# app/routes/dashboard.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.dashboard_schema import DashboardOverviewResponse
from app.services.dashboard_service import dashboard_service
from app.dependencies.auth_dependencies import require_super_admin

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

# GET /api/dashboard/overview  ← super admin only
# Bundles what the super-admin dashboard used to fetch as ~6 separate calls
# (colleges list, college-master list, university list, students/count,
# domains/platform-stats/active-count, schedules/platform-stats/today-count,
# analytics/monthly-performance) into one response, for the stats + recent
# signups + performance chart. University/college dropdown *options*
# themselves still come from universityApi.list / collegeApi.list — this
# only replaces the filtered stats that were being recomputed client-side.
@router.get("/overview", response_model=DashboardOverviewResponse)
async def get_dashboard_overview(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT
):
    return await dashboard_service.get_overview(
        db,
        university_id=university_id,
        college_id=college_id,
    )