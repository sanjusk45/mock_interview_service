# app/services/report_service.py
import csv
import io
import os
import uuid
from datetime import datetime, date, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException
from app.models.report_model import PlatformReport
from app.models.college_model import College
from app.models.college_master_model import CollegeMaster
from app.utils.file_upload_utils import UPLOAD_DIR, ensure_folder
from app.schemas.report_schema import ALLOWED_REPORT_TYPES
from app.services.billing_service import billing_service
from app.services.analytics_service import analytics_service
from app.services.student_service import student_service
from app.services.domain_service import domain_service

REPORTS_FOLDER = "reports"


def _default_name(report_type: str) -> str:
    return f"{report_type} Report — {date.today().isoformat()}"


class ReportService:

    # ── List (paginated, optional type filter) ──────────────────────────────
    async def list_reports(
        self,
        db: AsyncSession,
        type: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(PlatformReport)
        if type:
            query = query.where(PlatformReport.type == type)
        query = query.order_by(PlatformReport.created_at.desc())

        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        reports = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "items": reports}

    async def get_report(self, db: AsyncSession, report_id: uuid.UUID) -> PlatformReport:
        report = (await db.execute(
            select(PlatformReport).where(PlatformReport.id == report_id)
        )).scalar_one_or_none()
        if not report:
            raise HTTPException(status_code=404, detail="Report not found.")
        return report

    async def delete_report(self, db: AsyncSession, report_id: uuid.UUID) -> None:
        report = await self.get_report(db, report_id)
        if report.storage_key:
            file_path = os.path.join(UPLOAD_DIR, report.storage_key)
            if os.path.exists(file_path):
                os.remove(file_path)
        await db.delete(report)
        await db.commit()

    # ── Generate ──────────────────────────────────────────────────────────
    async def generate_report(
        self,
        db: AsyncSession,
        report_type: str,
        name: str | None,
        generated_by: int,
    ) -> PlatformReport:
        if report_type not in ALLOWED_REPORT_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid report type. Allowed: {ALLOWED_REPORT_TYPES}")

        report = PlatformReport(
            name=name or _default_name(report_type),
            type=report_type,
            format="csv",
            status="Generating",
            generated_by=generated_by,
        )
        db.add(report)
        await db.commit()
        await db.refresh(report)

        try:
            csv_bytes = await self._build_csv(db, report_type)

            folder_path = ensure_folder(REPORTS_FOLDER)
            filename = f"{report.id}.csv"
            file_path = os.path.join(folder_path, filename)
            with open(file_path, "wb") as f:
                f.write(csv_bytes)

            report.storage_key = f"{REPORTS_FOLDER}/{filename}"
            report.file_size_bytes = len(csv_bytes)
            report.status = "Ready"
        except Exception as exc:
            report.status = "Failed"
            report.error_message = str(exc)

        await db.commit()
        await db.refresh(report)
        return report

    # ── Report content builders ──────────────────────────────────────────────
    # Each builder reuses the SAME service methods that already power the
    # super-admin dashboard/analytics/billing pages, so a report always
    # matches what's on screen — no separate aggregation logic to drift.
    async def _build_csv(self, db: AsyncSession, report_type: str) -> bytes:
        buffer = io.StringIO()
        writer = csv.writer(buffer)

        if report_type == "Usage":
            await self._write_usage(db, writer)
        elif report_type == "Summary":
            await self._write_summary(db, writer)
        elif report_type == "Billing":
            await self._write_billing(db, writer)
        elif report_type == "Analytics":
            await self._write_analytics(db, writer)

        return buffer.getvalue().encode("utf-8")

    async def _write_usage(self, db: AsyncSession, writer) -> None:
        total_students = await student_service.get_count(db)
        active_domains = await domain_service.count_active_platform(db)
        total_colleges = (await db.execute(select(func.count()).select_from(College))).scalar_one()

        writer.writerow(["Metric", "Value"])
        writer.writerow(["Total Colleges", total_colleges])
        writer.writerow(["Total Students", total_students])
        writer.writerow(["Active Domains", active_domains])
        writer.writerow(["Generated At", datetime.now(timezone.utc).isoformat()])

    async def _write_summary(self, db: AsyncSession, writer) -> None:
        query = (
            select(College, CollegeMaster.college_name)
            .join(CollegeMaster, CollegeMaster.id == College.college_master_id)
            .order_by(College.created_at.desc())
        )
        rows = (await db.execute(query)).all()

        writer.writerow(["College Name", "Status", "Students Count", "Created At"])
        for college, name in rows:
            writer.writerow([name, college.status, college.students_count, college.created_at.isoformat()])

    async def _write_billing(self, db: AsyncSession, writer) -> None:
        overview = await billing_service.get_overview(db)
        writer.writerow(["Metric", "Value"])
        writer.writerow(["Current Month Amount", overview["current_month_amount"]])
        writer.writerow(["Current Month Due Date", overview["current_month_due_date"]])
        writer.writerow(["YTD Revenue", overview["ytd_revenue"]])
        writer.writerow(["YTD Growth %", overview["ytd_growth_pct"]])
        writer.writerow(["Paying Colleges", overview["paying_colleges"]])
        current_plan = overview.get("current_plan")
        writer.writerow(["Most Common Plan", current_plan.name if current_plan else "—"])

    async def _write_analytics(self, db: AsyncSession, writer) -> None:
        overview = await analytics_service.get_overview(db)
        monthly = await analytics_service.get_monthly_performance(db)
        domains = await analytics_service.get_domain_usage(db)

        writer.writerow(["Section", "Metric", "Value"])
        writer.writerow(["Overview", "Interviews This Month", overview["interviews_this_month"]])
        writer.writerow(["Overview", "Growth % MoM", overview["interviews_growth_pct"]])
        writer.writerow(["Overview", "Avg Score", overview["avg_score"]])
        writer.writerow(["Overview", "Completion Rate %", overview["completion_rate"]])
        writer.writerow([])
        writer.writerow(["Monthly Performance", "Month", "Avg Score"])
        for point in monthly["items"]:
            writer.writerow(["", point["month"], point["score"]])
        writer.writerow([])
        writer.writerow(["Domain Usage", "Domain", "Questions"])
        for d in domains["items"]:
            writer.writerow(["", d["name"], d["questions"]])


report_service = ReportService()