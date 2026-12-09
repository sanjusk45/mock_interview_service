# app/services/student_dashboard_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.result_model import InterviewResult
from app.models.domain_model import Domain


class StudentDashboardService:

    async def get_overview(self, db: AsyncSession, student_id: uuid.UUID) -> dict:
        # All results for this student, joined to Domain once so we get real
        # names instead of the frontend's domainId.slice(0, 8) workaround.
        query = (
            select(InterviewResult, Domain.name.label("domain_name"))
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .where(InterviewResult.student_id == student_id)
            .order_by(InterviewResult.interviewed_at.desc())
        )
        rows = (await db.execute(query)).all()

        if not rows:
            return {
                "count": 0,
                "avg_score": 0.0,
                "best_domain": None,
                "best_domain_avg": 0.0,
                "recent": [],
                "trend": [],
            }

        count = len(rows)
        avg_score = round(sum(float(r.score) for r, _ in rows) / count, 1)

        # Best domain: highest average score across domains this student has
        # taken more than one interview in (or just one, ties resolve to
        # whichever is iterated first — matches the original frontend logic,
        # which had the same behavior).
        domain_totals: dict[str, dict] = {}
        for result, domain_name in rows:
            entry = domain_totals.setdefault(domain_name, {"total": 0.0, "count": 0})
            entry["total"] += float(result.score)
            entry["count"] += 1

        best_domain = None
        best_domain_avg = 0.0
        for name, agg in domain_totals.items():
            domain_avg = agg["total"] / agg["count"]
            if domain_avg > best_domain_avg:
                best_domain_avg = domain_avg
                best_domain = name
        best_domain_avg = round(best_domain_avg, 1)

        # rows are already sorted interviewed_at desc for "recent"
        recent = [
            {
                "id": r.id,
                "verdict": r.verdict,
                "duration": r.duration,
                "interviewed_at": r.interviewed_at,
                "score": float(r.score),
            }
            for r, _ in rows[:4]
        ]

        # trend wants oldest-first, last 6 chronologically
        trend_rows = sorted(rows, key=lambda pair: pair[0].interviewed_at)[-6:]
        trend = [
            {"id": r.id, "interviewed_at": r.interviewed_at, "score": float(r.score)}
            for r, _ in trend_rows
        ]

        return {
            "count": count,
            "avg_score": avg_score,
            "best_domain": best_domain,
            "best_domain_avg": best_domain_avg,
            "recent": recent,
            "trend": trend,
        }


student_dashboard_service = StudentDashboardService()