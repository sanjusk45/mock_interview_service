# app/services/billing_service.py
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract
from fastapi import HTTPException
from app.models.billing_model import BillingPlan, CollegeSubscription, Invoice
from app.schemas.billing_schema import (
    InvoiceCreateRequest, InvoiceUpdateRequest,
    SubscriptionCreateRequest, SubscriptionUpdateRequest,
)


def _next_invoice_number(count: int) -> str:
    return f"INV-{datetime.now().year}-{str(count + 1).zfill(3)}"


class BillingService:

    # ── Plans ─────────────────────────────────────────────────────────────────
    async def list_plans(self, db: AsyncSession) -> dict:
        result = await db.execute(select(BillingPlan).where(BillingPlan.is_active == True))
        plans = result.scalars().all()
        return {"total": len(plans), "items": plans}

    async def get_plan_by_id(self, db: AsyncSession, plan_id: int) -> BillingPlan:
        plan = (await db.execute(select(BillingPlan).where(BillingPlan.id == plan_id))).scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found.")
        return plan

    # ── Subscriptions ─────────────────────────────────────────────────────────
    async def create_subscription(
        self, db: AsyncSession,
        data: SubscriptionCreateRequest,
        created_by: int | None = None,
    ) -> CollegeSubscription:
        existing = (await db.execute(
            select(CollegeSubscription).where(CollegeSubscription.college_id == data.college_id)
        )).scalar_one_or_none()

        if existing:
            existing.plan_id = data.plan_id
            existing.status = "Active"
            existing.started_at = datetime.now(timezone.utc)
            existing.modified_by = created_by
            await db.commit()
            await db.refresh(existing)
            return existing

        sub = CollegeSubscription(
            college_id=data.college_id,
            plan_id=data.plan_id,
            created_by=created_by,
        )
        db.add(sub)
        await db.commit()
        await db.refresh(sub)
        return sub

    async def get_subscription(self, db: AsyncSession, college_id: uuid.UUID) -> CollegeSubscription | None:
        return (await db.execute(
            select(CollegeSubscription).where(CollegeSubscription.college_id == college_id)
        )).scalar_one_or_none()

    async def list_subscriptions(
        self, db: AsyncSession,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(CollegeSubscription)
        if status:
            query = query.where(CollegeSubscription.status == status)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        subs = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "items": subs}

    async def update_subscription(
        self, db: AsyncSession,
        college_id: uuid.UUID,
        data: SubscriptionUpdateRequest,
        modified_by: int | None = None,
    ) -> CollegeSubscription:
        sub = await self.get_subscription(db, college_id)
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found.")
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(sub, field, value)
        sub.modified_by = modified_by
        await db.commit()
        await db.refresh(sub)
        return sub

    async def cancel_subscription(
        self, db: AsyncSession,
        college_id: uuid.UUID,
        modified_by: int | None = None,
    ) -> CollegeSubscription:
        sub = await self.get_subscription(db, college_id)
        if not sub:
            raise HTTPException(status_code=404, detail="Subscription not found.")
        sub.status = "Cancelled"
        sub.modified_by = modified_by
        await db.commit()
        await db.refresh(sub)
        return sub

    # ── Invoices ──────────────────────────────────────────────────────────────
    async def create_invoice(
        self, db: AsyncSession,
        data: InvoiceCreateRequest,
        created_by: int | None = None,
    ) -> Invoice:
        count_result = await db.execute(select(func.count()).select_from(Invoice))
        count = count_result.scalar_one()

        invoice = Invoice(
            invoice_number=_next_invoice_number(count),
            college_id=data.college_id,
            plan_id=data.plan_id,
            colleges_count=data.colleges_count,
            amount=data.amount,
            currency=data.currency,
            period_start=data.period_start,
            period_end=data.period_end,
            due_date=data.due_date,
            notes=data.notes,
            created_by=created_by,
        )
        db.add(invoice)
        await db.commit()
        await db.refresh(invoice)
        return invoice

    async def list_invoices(
        self, db: AsyncSession,
        college_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Invoice)
        if college_id:
            query = query.where(Invoice.college_id == college_id)
        if status:
            query = query.where(Invoice.status == status)
        query = query.order_by(Invoice.created_at.desc())
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        invoices = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "items": invoices}

    async def get_invoice(self, db: AsyncSession, invoice_id: int) -> Invoice:
        invoice = (await db.execute(select(Invoice).where(Invoice.id == invoice_id))).scalar_one_or_none()
        if not invoice:
            raise HTTPException(status_code=404, detail="Invoice not found.")
        return invoice

    async def update_invoice(
        self, db: AsyncSession,
        invoice_id: int,
        data: InvoiceUpdateRequest,
        modified_by: int | None = None,
    ) -> Invoice:
        invoice = await self.get_invoice(db, invoice_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(invoice, field, value)
        if data.status == "Paid" and not invoice.paid_at:
            invoice.paid_at = datetime.now(timezone.utc)
        invoice.modified_by = modified_by
        await db.commit()
        await db.refresh(invoice)
        return invoice

    # ── Overview ──────────────────────────────────────────────────────────────
    async def get_overview(self, db: AsyncSession) -> dict:
        now = datetime.now(timezone.utc)
        year, month = now.year, now.month

        cur_amt = (await db.execute(
            select(func.sum(Invoice.amount)).where(
                extract("year", Invoice.period_start) == year,
                extract("month", Invoice.period_start) == month,
            )
        )).scalar_one() or Decimal(0)

        due_inv = (await db.execute(
            select(Invoice).where(
                extract("year", Invoice.period_start) == year,
                extract("month", Invoice.period_start) == month,
            ).order_by(Invoice.due_date)
        )).scalars().first()

        ytd = (await db.execute(
            select(func.sum(Invoice.amount)).where(
                extract("year", Invoice.period_start) == year,
                Invoice.status == "Paid",
            )
        )).scalar_one() or Decimal(0)

        last_ytd = (await db.execute(
            select(func.sum(Invoice.amount)).where(
                extract("year", Invoice.period_start) == year - 1,
                Invoice.status == "Paid",
            )
        )).scalar_one() or Decimal(0)

        growth = float(((ytd - last_ytd) / last_ytd * 100)) if last_ytd else 0.0

        paying = (await db.execute(
            select(func.count()).select_from(CollegeSubscription).where(CollegeSubscription.status == "Active")
        )).scalar_one()

        popular = (await db.execute(
            select(CollegeSubscription.plan_id, func.count().label("cnt"))
            .where(CollegeSubscription.status == "Active")
            .group_by(CollegeSubscription.plan_id)
            .order_by(func.count().desc()).limit(1)
        )).first()

        current_plan = None
        if popular:
            current_plan = (await db.execute(
                select(BillingPlan).where(BillingPlan.id == popular[0])
            )).scalar_one_or_none()

        return {
            "current_month_amount": cur_amt,
            "current_month_due_date": due_inv.due_date if due_inv else None,
            "ytd_revenue": ytd,
            "ytd_growth_pct": round(growth, 1),
            "paying_colleges": paying,
            "current_plan": current_plan,
        }

billing_service = BillingService()