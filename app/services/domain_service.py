# app/services/domain_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.domain_model import Domain
from app.models.college_model import College
from app.schemas.domain_schema import DomainCreateRequest, DomainStatusUpdateRequest, DomainUpdateRequest

class DomainService:

    # ── Create ────────────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        data: DomainCreateRequest,
    ) -> Domain:
        # Check duplicate name within college
        if (await db.execute(
            select(Domain).where(
                Domain.college_id == college_id,
                Domain.name == data.name,
            )
        )).scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Domain already exists in this college.",
            )

        if data.status not in ("Active", "Inactive"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Status must be Active or Inactive.",
            )

        # College must exist to have its counter updated — also guards
        # against an orphaned domain if college_id were ever wrong.
        college = (await db.execute(
            select(College).where(College.id == college_id)
        )).scalar_one_or_none()
        if not college:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="College not found.")

        domain = Domain(
            college_id=college_id,
            name=data.name,
            status=data.status,
        )
        db.add(domain)

        # Keep College.domains_count in sync — stored counter, not computed
        # on the fly (see college_model.py), same pattern as
        # students_count in student_service.register(). Same transaction
        # as the domain insert so the two can never drift apart.
        college.domains_count += 1

        await db.commit()
        await db.refresh(domain)
        return domain

    # ── List (scoped to college) ──────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        status: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Domain).where(Domain.college_id == college_id)
        if status:
            query = query.where(Domain.status == status)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        domains = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "domains": domains}

    # ── Platform-wide active count (super admin) ────────────────────
    # Unlike get_all() above, this has no college_id filter — it counts
    # Active domains across every college, for the super-admin dashboard.
    # domains_count on College can't answer this: it counts Active +
    # Inactive together (see create()/delete() below), so this needs a
    # real query against status instead of the stored counter.
    async def count_active_platform(self, db: AsyncSession) -> int:
        result = await db.execute(
            select(func.count()).select_from(Domain).where(Domain.status == "Active")
        )
        return result.scalar_one()

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        domain_id: str,
        college_id: uuid.UUID,
    ) -> Domain:
        domain = (await db.execute(
            select(Domain).where(
                Domain.id == domain_id,
                Domain.college_id == college_id,
            )
        )).scalar_one_or_none()
        if not domain:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Domain not found.")
        return domain

    # ── Update name ──────────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        domain_id: str,
        college_id: uuid.UUID,
        data: DomainUpdateRequest,
    ) -> Domain:
        domain = await self.get_by_id(db, domain_id, college_id)
        if data.name is not None and data.name.strip() and data.name.strip() != domain.name:
            new_name = data.name.strip()
            if (await db.execute(
                select(Domain).where(
                    Domain.college_id == college_id,
                    Domain.name == new_name,
                    Domain.id != domain.id,
                )
            )).scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Domain already exists in this college.",
                )
            domain.name = new_name
        await db.commit()
        await db.refresh(domain)
        return domain

    # ── Toggle status ─────────────────────────────────────────────
    async def toggle_status(
        self,
        db: AsyncSession,
        domain_id: str,
        college_id: uuid.UUID,
    ) -> Domain:
        domain = await self.get_by_id(db, domain_id, college_id)
        domain.status = "Inactive" if domain.status == "Active" else "Active"
        await db.commit()
        await db.refresh(domain)
        return domain

    # ── Update status explicitly ──────────────────────────────────
    async def update_status(
        self,
        db: AsyncSession,
        domain_id: str,
        college_id: uuid.UUID,
        data: DomainStatusUpdateRequest,
    ) -> Domain:
        if data.status not in ("Active", "Inactive"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Status must be Active or Inactive.",
            )
        domain = await self.get_by_id(db, domain_id, college_id)
        domain.status = data.status
        await db.commit()
        await db.refresh(domain)
        return domain

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        domain_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        domain = await self.get_by_id(db, domain_id, college_id)

        # Mirror the increment in create() — decrement the owning
        # college's domains_count so it stays accurate after deletion.
        college = (await db.execute(
            select(College).where(College.id == college_id)
        )).scalar_one_or_none()
        if college and college.domains_count > 0:
            college.domains_count -= 1

        await db.delete(domain)
        await db.commit()
        return {"message": "Domain deleted successfully."}

domain_service = DomainService()