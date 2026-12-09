# app/services/topic_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.topic_model import Topic
from app.models.domain_model import Domain
from app.models.question_model import Question
from app.schemas.topic_schema import TopicCreateRequest, TopicAttachmentUpdate, TopicUpdateRequest

class TopicService:

    # ── Create ────────────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        domain_id: uuid.UUID,
        data: TopicCreateRequest,
    ) -> Topic:
        if (await db.execute(
            select(Topic).where(
                Topic.domain_id == domain_id,
                Topic.name == data.name,
            )
        )).scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Topic already exists in this domain.",
            )

        topic = Topic(domain_id=domain_id, name=data.name)
        db.add(topic)

        # Keep the domain's cached topics_count in sync — the domain cards
        # on the admin dashboard read this column directly rather than
        # counting topics on every request.
        domain = (await db.execute(
            select(Domain).where(Domain.id == domain_id)
        )).scalar_one_or_none()
        if domain:
            domain.topics_count = (domain.topics_count or 0) + 1

        await db.commit()
        await db.refresh(topic)
        return topic

    # ── List (scoped to domain) ───────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        domain_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Topic).where(Topic.domain_id == domain_id)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        topics = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "topics": topics}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        topic_id: str,
        domain_id: uuid.UUID,
    ) -> Topic:
        topic = (await db.execute(
            select(Topic).where(
                Topic.id == topic_id,
                Topic.domain_id == domain_id,
            )
        )).scalar_one_or_none()
        if not topic:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
        return topic

    # ── Update attachment (after file upload to storage) ──────────
    async def update_attachment(
        self,
        db: AsyncSession,
        topic_id: str,
        domain_id: uuid.UUID,
        data: TopicAttachmentUpdate,
    ) -> Topic:
        topic = await self.get_by_id(db, topic_id, domain_id)
        topic.attachment_name = data.attachment_name
        topic.attachment_url = data.attachment_url
        topic.attachment_storage_key = data.attachment_storage_key
        topic.attachment_mime_type = data.attachment_mime_type
        topic.attachment_size_bytes = data.attachment_size_bytes
        await db.commit()
        await db.refresh(topic)
        return topic

    # ── Update (rename) ─────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        topic_id: str,
        domain_id: uuid.UUID,
        data: TopicUpdateRequest,
    ) -> Topic:
        topic = await self.get_by_id(db, topic_id, domain_id)
        if data.name is not None and data.name.strip() and data.name.strip() != topic.name:
            new_name = data.name.strip()
            if (await db.execute(
                select(Topic).where(
                    Topic.domain_id == domain_id,
                    Topic.name == new_name,
                    Topic.id != topic.id,
                )
            )).scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Topic already exists in this domain.",
                )
            topic.name = new_name
        await db.commit()
        await db.refresh(topic)
        return topic

    # ── Remove attachment ─────────────────────────────────────────
    async def remove_attachment(
        self,
        db: AsyncSession,
        topic_id: str,
        domain_id: uuid.UUID,
    ) -> Topic:
        topic = await self.get_by_id(db, topic_id, domain_id)
        topic.attachment_name = None
        topic.attachment_url = None
        topic.attachment_storage_key = None
        topic.attachment_mime_type = None
        topic.attachment_size_bytes = None
        await db.commit()
        await db.refresh(topic)
        return topic

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        topic_id: str,
        domain_id: uuid.UUID,
    ) -> dict:
        topic = await self.get_by_id(db, topic_id, domain_id)

        # Questions aren't linked with a DB-level cascade, so remove them
        # explicitly to avoid orphaned rows, and to keep the domain's
        # cached questions_count accurate.
        questions = (await db.execute(
            select(Question).where(Question.topic_id == topic.id)
        )).scalars().all()
        removed_questions = len(questions)
        for q in questions:
            await db.delete(q)

        await db.delete(topic)

        domain = (await db.execute(
            select(Domain).where(Domain.id == domain_id)
        )).scalar_one_or_none()
        if domain:
            domain.topics_count = max(0, (domain.topics_count or 0) - 1)
            domain.questions_count = max(0, (domain.questions_count or 0) - removed_questions)

        await db.commit()
        return {"message": "Topic deleted successfully."}

topic_service = TopicService()