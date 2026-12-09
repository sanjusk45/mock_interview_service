# app/services/dashboard_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.college_model import College
from app.models.college_master_model import CollegeMaster
from app.models.domain_model import Domain
from app.services.student_service import student_service
from app.services.domain_service import domain_service
from app.services.schedule_service import schedule_service
from app.services.analytics_service import analytics_service


class DashboardService:

    # ── Colleges: total count + 4 most recent, filtered ─────────────────────
    # Mirrors the same college.university_id / college.id filtering the
    # frontend was doing client-side (collegesForSelectedUniversity /
    # filteredColleges in dashboard.tsx) — moved server-side so a single
    # call returns the already-filtered, already-sorted result.
    async def _get_colleges_summary(
        self,
        db: AsyncSession,
        university_id: int | None,
        college_id: uuid.UUID | None,
    ) -> tuple[int, list[dict]]:
        query = select(College)
        if college_id:
            query = query.where(College.id == college_id)
        elif university_id:
            query = query.where(College.university_id == university_id)

        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()

        recent_query = (
            select(College, CollegeMaster.college_name)
            .join(CollegeMaster, CollegeMaster.id == College.college_master_id)
            .order_by(College.created_at.desc())
            .limit(4)
        )
        if college_id:
            recent_query = recent_query.where(College.id == college_id)
        elif university_id:
            recent_query = recent_query.where(College.university_id == university_id)

        rows = (await db.execute(recent_query)).all()
        recent = [
            {
                "id": college.id,
                "college_name": name,
                "students_count": college.students_count,
                "status": college.status,
                "created_at": college.created_at,
            }
            for college, name in rows
        ]
        return total, recent

    # ── Combined overview (single call for the super-admin dashboard) ───────
    async def get_overview(
        self,
        db: AsyncSession,
        university_id: int | None = None,
        college_id: uuid.UUID | None = None,
    ) -> dict:
        total_colleges, recent_colleges = await self._get_colleges_summary(
            db, university_id=university_id, college_id=college_id
        )

        total_students = await student_service.get_count(
            db, university_id=university_id, college_id=college_id
        )

        # Active domains stays platform-wide/unfiltered — same limitation
        # noted in dashboard.tsx: domain_service.count_active_platform
        # doesn't take university/college filters today.
        active_domains = await domain_service.count_active_platform(db)

        interviews_today = await schedule_service.count_today_platform(
            db, university_id=university_id, college_id=college_id
        )

        monthly_performance = await analytics_service.get_monthly_performance(
            db, university_id=university_id, college_id=college_id
        )

        return {
            "total_colleges": total_colleges,
            "recent_colleges": recent_colleges,
            "total_students": total_students,
            "active_domains": active_domains,
            "interviews_today": interviews_today,
            "monthly_performance": monthly_performance["items"],
        }


dashboard_service = DashboardService()