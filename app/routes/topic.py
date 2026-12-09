# app/routes/topic.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.topic_schema import (
    TopicCreateRequest,
    TopicUpdateRequest,
    TopicAttachmentUpdate,
    TopicResponse,
    TopicListResponse,
)
from app.services.topic_service import topic_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/domains/{domain_id}/topics", tags=["Topics"])

# POST /api/domains/{domain_id}/topics
@router.post("", response_model=TopicResponse, status_code=201)
async def create_topic(
    domain_id: uuid.UUID,
    data: TopicCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.create(db, domain_id=domain_id, data=data)

# GET /api/domains/{domain_id}/topics
@router.get("", response_model=TopicListResponse)
async def list_topics(
    domain_id: uuid.UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.get_all(db, domain_id=domain_id, skip=skip, limit=limit)

# GET /api/domains/{domain_id}/topics/{topic_id}
@router.get("/{topic_id}", response_model=TopicResponse)
async def get_topic(
    domain_id: uuid.UUID,
    topic_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.get_by_id(db, topic_id=topic_id, domain_id=domain_id)

# PATCH /api/domains/{domain_id}/topics/{topic_id}  ← rename
@router.patch("/{topic_id}", response_model=TopicResponse)
async def update_topic(
    domain_id: uuid.UUID,
    topic_id: str,
    data: TopicUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.update(db, topic_id=topic_id, domain_id=domain_id, data=data)

# PATCH /api/domains/{domain_id}/topics/{topic_id}/attachment
# Called after file is uploaded to object storage
@router.patch("/{topic_id}/attachment", response_model=TopicResponse)
async def update_topic_attachment(
    domain_id: uuid.UUID,
    topic_id: str,
    data: TopicAttachmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.update_attachment(db, topic_id=topic_id, domain_id=domain_id, data=data)

# DELETE /api/domains/{domain_id}/topics/{topic_id}/attachment
@router.delete("/{topic_id}/attachment", response_model=TopicResponse)
async def remove_topic_attachment(
    domain_id: uuid.UUID,
    topic_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.remove_attachment(db, topic_id=topic_id, domain_id=domain_id)

# DELETE /api/domains/{domain_id}/topics/{topic_id}
@router.delete("/{topic_id}")
async def delete_topic(
    domain_id: uuid.UUID,
    topic_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await topic_service.delete(db, topic_id=topic_id, domain_id=domain_id)