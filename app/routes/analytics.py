# app/routes/analytics.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.analytics_schema import (
    AnalyticsOverviewResponse,
    MonthlyPerformanceResponse,
    DomainUsageResponse,
)
from app.services.analytics_service import analytics_service
from app.dependencies.auth_dependencies import require_super_admin

router = APIRouter(prefix="/analytics", tags=["Analytics"])

# All three endpoints share the same University / College filter params as
# the super-admin dashboard's dropdowns (see schedule.py's
# platform-stats/today-count for the same pattern). college_id narrows
# further than university_id, so if both are sent, college_id wins.

# GET /api/analytics/overview  ← super admin only
@router.get("/overview", response_model=AnalyticsOverviewResponse)
async def get_overview(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT
):
    return await analytics_service.get_overview(
        db,
        university_id=university_id,
        college_id=college_id,
    )

# GET /api/analytics/monthly-performance  ← super admin only
@router.get("/monthly-performance", response_model=MonthlyPerformanceResponse)
async def get_monthly_performance(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    months: int = Query(6, ge=1, le=24),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT
):
    return await analytics_service.get_monthly_performance(
        db,
        university_id=university_id,
        college_id=college_id,
        months=months,
    )

# GET /api/analytics/domain-usage  ← super admin only
@router.get("/domain-usage", response_model=DomainUsageResponse)
async def get_domain_usage(
    university_id: int | None = Query(None),
    college_id: uuid.UUID | None = Query(None),
    limit: int = Query(6, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),      # 🔒 JWT
):
    return await analytics_service.get_domain_usage(
        db,
        university_id=university_id,
        college_id=college_id,
        limit=limit,
    )