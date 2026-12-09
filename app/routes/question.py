# app/routes/question.py
import uuid
from fastapi import APIRouter, Depends, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.question_schema import (
    QuestionCreateRequest,
    QuestionUpdateRequest,
    QuestionAttachmentUpdate,
    QuestionResponse,
    QuestionListResponse,
)
from app.services.question_service import question_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/topics/{topic_id}/questions", tags=["Questions"])

# POST /api/topics/{topic_id}/questions
@router.post("", response_model=QuestionResponse, status_code=201)
async def create_question(
    topic_id: uuid.UUID,
    data: QuestionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.create(db, topic_id=topic_id, data=data)

# POST /api/topics/{topic_id}/questions/bulk
@router.post("/bulk", status_code=201)
async def bulk_create_questions(
    topic_id: uuid.UUID,
    questions: list[QuestionCreateRequest],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.bulk_create(db, topic_id=topic_id, questions=questions)

# POST /api/topics/{topic_id}/questions/bulk-upload
# Upload a .txt/.pdf/.docx question bank file — an AI agent reads it and
# extracts structured questions (for MCQ: options + correct answer, even
# if the file only lists the correct answer), then bulk-creates them.
# Topic/Domain questions_count updates automatically via bulk_create().
@router.post("/bulk-upload", status_code=201)
async def bulk_upload_questions(
    topic_id: uuid.UUID,
    file: UploadFile = File(...),
    question_type: str = Form("MCQ"),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    file_bytes = await file.read()
    return await question_service.bulk_create_from_file(
        db,
        topic_id=topic_id,
        filename=file.filename or "",
        file_bytes=file_bytes,
        question_type=question_type,
    )

# GET /api/topics/{topic_id}/questions
@router.get("", response_model=QuestionListResponse)
async def list_questions(
    topic_id: uuid.UUID,
    type: str | None = Query(None),
    difficulty: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.get_all(
        db, topic_id=topic_id,
        type=type, difficulty=difficulty,
        skip=skip, limit=limit,
    )

# GET /api/topics/{topic_id}/questions/{question_id}
@router.get("/{question_id}", response_model=QuestionResponse)
async def get_question(
    topic_id: uuid.UUID,
    question_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.get_by_id(db, question_id=question_id, topic_id=topic_id)

# PATCH /api/topics/{topic_id}/questions/{question_id}
@router.patch("/{question_id}", response_model=QuestionResponse)
async def update_question(
    topic_id: uuid.UUID,
    question_id: str,
    data: QuestionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.update(db, question_id=question_id, topic_id=topic_id, data=data)

# PATCH /api/topics/{topic_id}/questions/{question_id}/attachment
@router.patch("/{question_id}/attachment", response_model=QuestionResponse)
async def update_question_attachment(
    topic_id: uuid.UUID,
    question_id: str,
    data: QuestionAttachmentUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.update_attachment(db, question_id=question_id, topic_id=topic_id, data=data)

# DELETE /api/topics/{topic_id}/questions/{question_id}
@router.delete("/{question_id}")
async def delete_question(
    topic_id: uuid.UUID,
    question_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.delete(db, question_id=question_id, topic_id=topic_id)

# DELETE /api/topics/{topic_id}/questions/bulk
@router.delete("/bulk")
async def bulk_delete_questions(
    topic_id: uuid.UUID,
    question_ids: list[str],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await question_service.bulk_delete(db, topic_id=topic_id, question_ids=question_ids)