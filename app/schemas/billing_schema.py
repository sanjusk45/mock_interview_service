# app/schemas/billing_schema.py
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from pydantic import BaseModel

# ── Plans ─────────────────────────────────────────────────────────────────────
class BillingPlanResponse(BaseModel):
    id: int
    name: str
    price: Decimal | None
    per: str
    features: list[Any]
    is_active: bool
    created_by: int | None
    modified_by: int | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class BillingPlanListResponse(BaseModel):
    total: int
    items: list[BillingPlanResponse]

# ── Subscriptions ─────────────────────────────────────────────────────────────
class SubscriptionCreateRequest(BaseModel):
    college_id: uuid.UUID
    plan_id: int

class SubscriptionUpdateRequest(BaseModel):
    plan_id: int | None = None
    status: str | None = None

class SubscriptionResponse(BaseModel):
    id: int
    college_id: uuid.UUID
    plan_id: int
    status: str
    started_at: datetime
    expires_at: datetime | None
    created_by: int | None
    modified_by: int | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class SubscriptionListResponse(BaseModel):
    total: int
    items: list[SubscriptionResponse]

# ── Invoices ──────────────────────────────────────────────────────────────────
class InvoiceCreateRequest(BaseModel):
    college_id: uuid.UUID | None = None
    plan_id: int | None = None
    colleges_count: int = 0
    amount: Decimal
    currency: str = "INR"
    period_start: date
    period_end: date
    due_date: date
    notes: str | None = None

class InvoiceUpdateRequest(BaseModel):
    status: str | None = None
    paid_at: datetime | None = None
    notes: str | None = None

class InvoiceResponse(BaseModel):
    id: int
    invoice_number: str
    college_id: uuid.UUID | None
    plan_id: int | None
    colleges_count: int
    amount: Decimal
    currency: str
    status: str
    period_start: date
    period_end: date
    due_date: date
    paid_at: datetime | None
    notes: str | None
    created_by: int | None
    modified_by: int | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}

class InvoiceListResponse(BaseModel):
    total: int
    items: list[InvoiceResponse]

# ── Overview ──────────────────────────────────────────────────────────────────
class BillingOverviewResponse(BaseModel):
    current_month_amount: Decimal
    current_month_due_date: date | None
    ytd_revenue: Decimal
    ytd_growth_pct: float
    paying_colleges: int
    current_plan: BillingPlanResponse | None