# app/services/student_performance_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.result_model import InterviewResult
from app.models.domain_model import Domain


class StudentPerformanceService:

    async def get_overview(self, db: AsyncSession, student_id: uuid.UUID) -> dict:
        query = (
            select(InterviewResult, Domain.name.label("domain_name"))
            .join(Domain, Domain.id == InterviewResult.domain_id)
            .where(InterviewResult.student_id == student_id)
            .order_by(InterviewResult.interviewed_at.asc())
        )
        rows = (await db.execute(query)).all()

        if not rows:
            return {
                "avg_score": 0.0,
                "growth": 0.0,
                "strongest_domain": None,
                "strongest_domain_avg": 0.0,
                "active_days": 0,
                "trend": [],
                "by_domain": [],
            }

        # result.score is a decimal.Decimal (DB is a NUMERIC/DECIMAL column).
        # Normalize to float right here, once, so every downstream
        # calculation (avg, growth, per-domain totals) is plain float math —
        # mixing Decimal with a float literal like 0.0 raises a TypeError.
        scores = [float(r.score) for r, _ in rows]
        avg_score = round(sum(scores) / len(scores), 1)

        # Growth: compare average of the first half of interviews
        # (chronologically) to the second half — same split logic the
        # frontend used to do client-side.
        half = max(1, len(rows) // 2)
        first_half = scores[:half]
        second_half = scores[half:] or scores[half - 1:]  # guard against empty tail
        first_half_avg = sum(first_half) / len(first_half)
        second_half_avg = sum(second_half) / len(second_half)
        growth = round(second_half_avg - first_half_avg, 1)

        # Per-domain aggregation, used for both "strongest domain" and the
        # full skill-breakdown list.
        domain_totals: dict[str, dict] = {}
        for result, domain_name in rows:
            entry = domain_totals.setdefault(domain_name, {"total": 0.0, "count": 0})
            entry["total"] += float(result.score)  # same Decimal-vs-float fix as above — result.score is still raw Decimal here
            entry["count"] += 1

        strongest_domain = None
        strongest_domain_avg = 0.0
        by_domain = []
        for name, agg in domain_totals.items():
            domain_avg = round(agg["total"] / agg["count"], 1)
            by_domain.append({"domain_name": name, "score": domain_avg})
            if domain_avg > strongest_domain_avg:
                strongest_domain_avg = domain_avg
                strongest_domain = name

        active_days = len({r.interviewed_at for r, _ in rows})

        trend_rows = rows[-8:]
        trend = [
            {"id": r.id, "interviewed_at": r.interviewed_at.isoformat(), "score": float(r.score)}
            for r, _ in trend_rows
        ]

        return {
            "avg_score": avg_score,
            "growth": growth,
            "strongest_domain": strongest_domain,
            "strongest_domain_avg": strongest_domain_avg,
            "active_days": active_days,
            "trend": trend,
            "by_domain": by_domain,
        }


student_performance_service = StudentPerformanceService()