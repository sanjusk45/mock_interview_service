# app/routes/billing.py
import uuid
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.billing_schema import (
    BillingPlanListResponse, BillingPlanResponse,
    SubscriptionCreateRequest, SubscriptionUpdateRequest,
    SubscriptionResponse, SubscriptionListResponse,
    InvoiceCreateRequest, InvoiceUpdateRequest,
    InvoiceResponse, InvoiceListResponse,
    BillingOverviewResponse,
)
from app.services.billing_service import billing_service
from app.dependencies.auth_dependencies import (
    require_super_admin,
    require_college_or_super_admin,  # ← allows both COLLEGE_ADMIN + ADMIN
)

router = APIRouter(prefix="/billing", tags=["Billing"])

# ── Plans (public) ────────────────────────────────────────────────────────────
@router.get("/plans", response_model=BillingPlanListResponse)
async def list_plans(db: AsyncSession = Depends(get_db)):
    return await billing_service.list_plans(db)

@router.get("/plans/{plan_id}", response_model=BillingPlanResponse)
async def get_plan(plan_id: int, db: AsyncSession = Depends(get_db)):
    return await billing_service.get_plan_by_id(db, plan_id)

# ── Overview (super admin only) ───────────────────────────────────────────────
@router.get("/overview", response_model=BillingOverviewResponse)
async def get_overview(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.get_overview(db)

# ── Subscriptions ─────────────────────────────────────────────────────────────
@router.post("/subscriptions", response_model=SubscriptionResponse, status_code=201)
async def create_subscription(
    data: SubscriptionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.create_subscription(
        db, data, created_by=int(current_user["sub"])
    )

@router.get("/subscriptions", response_model=SubscriptionListResponse)
async def list_subscriptions(
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.list_subscriptions(db, status=status, skip=skip, limit=limit)

# ← college admin can view their OWN subscription
@router.get("/subscriptions/{college_id}", response_model=SubscriptionResponse)
async def get_subscription(
    college_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_or_super_admin),
):
    if current_user.get("role") == "COLLEGE_ADMIN":
        if str(college_id) != str(current_user["sub"]):
            raise HTTPException(status_code=403, detail="Access denied.")

    sub = await billing_service.get_subscription(db, college_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found.")
    return sub

@router.patch("/subscriptions/{college_id}", response_model=SubscriptionResponse)
async def update_subscription(
    college_id: uuid.UUID,
    data: SubscriptionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.update_subscription(
        db, college_id, data, modified_by=int(current_user["sub"])
    )

@router.delete("/subscriptions/{college_id}", response_model=SubscriptionResponse)
async def cancel_subscription(
    college_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.cancel_subscription(
        db, college_id, modified_by=int(current_user["sub"])
    )

# ── Invoices ──────────────────────────────────────────────────────────────────
@router.post("/invoices", response_model=InvoiceResponse, status_code=201)
async def create_invoice(
    data: InvoiceCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.create_invoice(
        db, data, created_by=int(current_user["sub"])
    )

# ← college admin can view their OWN invoices
@router.get("/invoices", response_model=InvoiceListResponse)
async def list_invoices(
    college_id: uuid.UUID | None = Query(None),
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_or_super_admin),
):
    # College admin always scoped to their own college
    if current_user.get("role") == "COLLEGE_ADMIN":
        college_id = uuid.UUID(current_user["sub"])

    return await billing_service.list_invoices(
        db, college_id=college_id, status=status, skip=skip, limit=limit
    )

# ← college admin can view their OWN invoice
@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_or_super_admin),
):
    return await billing_service.get_invoice(db, invoice_id)

@router.patch("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    data: InvoiceUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),
):
    return await billing_service.update_invoice(
        db, invoice_id, data, modified_by=int(current_user["sub"])
    )