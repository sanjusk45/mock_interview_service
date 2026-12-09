# app/routes/module.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.module_schema import (
    ModuleCreateRequest,
    ModuleUpdateRequest,
    ModuleResponse,
    ModuleListResponse,
    ModuleQuestionImportItem,
    ModuleQuestionResponse,
    ModuleQuestionListResponse,
)
from app.services.module_service import module_service
from app.dependencies.auth_dependencies import require_college_admin
from app.utils.question_classify_utils import classify_batch

router = APIRouter(prefix="/modules", tags=["Modules"])

# POST /api/modules/classify-questions
# Best-effort AI classification for rows the client couldn't classify
# deterministically (e.g. a .txt file with no clear MCQ/code structure).
# Returns null for any question the agent couldn't confidently classify —
# the caller should keep its own default in that case.
@router.post("/classify-questions")
async def classify_questions(
    questions: list[str],
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return {"types": classify_batch(questions)}

# POST /api/modules
@router.post("", response_model=ModuleResponse, status_code=201)
async def create_module(
    data: ModuleCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.create(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        created_by=uuid.UUID(current_user["sub"]),
        data=data,
    )

# GET /api/modules
@router.get("", response_model=ModuleListResponse)
async def list_modules(
    level: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        level=level,
        skip=skip,
        limit=limit,
    )

# GET /api/modules/{module_id}
@router.get("/{module_id}", response_model=ModuleResponse)
async def get_module(
    module_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.get_by_id(
        db, module_id=module_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# PATCH /api/modules/{module_id}
@router.patch("/{module_id}", response_model=ModuleResponse)
async def update_module(
    module_id: str,
    data: ModuleUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.update(
        db, module_id=module_id,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )

# DELETE /api/modules/{module_id}
@router.delete("/{module_id}")
async def delete_module(
    module_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.delete(
        db, module_id=module_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# POST /api/modules/{module_id}/questions/import
@router.post("/{module_id}/questions/import", status_code=201)
async def import_questions(
    module_id: str,
    questions: list[ModuleQuestionImportItem],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.import_questions(
        db, module_id=module_id,
        college_id=uuid.UUID(current_user["sub"]),
        questions=questions,
    )

# GET /api/modules/{module_id}/questions
@router.get("/{module_id}/questions", response_model=ModuleQuestionListResponse)
async def list_module_questions(
    module_id: str,
    type: str | None = Query(None),
    difficulty: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.get_questions(
        db, module_id=module_id,
        college_id=uuid.UUID(current_user["sub"]),
        type=type, difficulty=difficulty,
        skip=skip, limit=limit,
    )

# DELETE /api/modules/{module_id}/questions/{question_id}
@router.delete("/{module_id}/questions/{question_id}")
async def delete_module_question(
    module_id: str,
    question_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await module_service.delete_question(
        db, module_id=module_id,
        question_id=question_id,
        college_id=uuid.UUID(current_user["sub"]),
    )