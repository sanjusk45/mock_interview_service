# app/services/module_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.learning_module_model import Module, ModuleQuestion
from app.schemas.module_schema import (
    ModuleCreateRequest,
    ModuleUpdateRequest,
    ModuleQuestionImportItem,
)

ALLOWED_LEVELS = {"Beginner", "Intermediate", "Advanced"}
LEVEL_TO_DIFFICULTY = {"Beginner": "Easy", "Intermediate": "Medium", "Advanced": "Hard"}

class ModuleService:

    # ── Create module ─────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        created_by: uuid.UUID,
        data: ModuleCreateRequest,
    ) -> Module:
        if data.level not in ALLOWED_LEVELS:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid level. Allowed: {ALLOWED_LEVELS}")

        if (await db.execute(
            select(Module).where(Module.college_id == college_id, Module.name == data.name)
        )).scalar_one_or_none():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Module already exists.")

        module = Module(
            college_id=college_id,
            name=data.name,
            level=data.level,
            duration=data.duration,
            created_by=created_by,
        )
        db.add(module)
        await db.commit()
        await db.refresh(module)
        return module

    # ── List (scoped to college) ──────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        college_id: uuid.UUID,
        level: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Module).where(Module.college_id == college_id)
        if level:
            query = query.where(Module.level == level)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        modules = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "modules": modules}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        module_id: str,
        college_id: uuid.UUID,
    ) -> Module:
        module = (await db.execute(
            select(Module).where(Module.id == module_id, Module.college_id == college_id)
        )).scalar_one_or_none()
        if not module:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found.")
        return module

    # ── Update ────────────────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        module_id: str,
        college_id: uuid.UUID,
        data: ModuleUpdateRequest,
    ) -> Module:
        module = await self.get_by_id(db, module_id, college_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(module, field, value)
        await db.commit()
        await db.refresh(module)
        return module

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        module_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        module = await self.get_by_id(db, module_id, college_id)
        await db.delete(module)
        await db.commit()
        return {"message": "Module deleted successfully."}

    # ── Import questions (bulk from file parse) ───────────────────
    async def import_questions(
        self,
        db: AsyncSession,
        module_id: str,
        college_id: uuid.UUID,
        questions: list[ModuleQuestionImportItem],
    ) -> dict:
        module = await self.get_by_id(db, module_id, college_id)
        default_difficulty = LEVEL_TO_DIFFICULTY[module.level]

        rows = [
            ModuleQuestion(
                module_id=module.id,
                topic=q.topic,
                text=q.text,
                type=q.type,
                difficulty=q.difficulty or default_difficulty,
                imported_from_name=q.imported_from_name,
                imported_from_storage_key=q.imported_from_storage_key,
                imported_from_mime_type=q.imported_from_mime_type,
            )
            for q in questions
        ]
        db.add_all(rows)
        await db.commit()
        return {"message": f"{len(rows)} questions imported successfully."}

    # ── List questions ────────────────────────────────────────────
    async def get_questions(
        self,
        db: AsyncSession,
        module_id: str,
        college_id: uuid.UUID,
        type: str | None = None,
        difficulty: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        await self.get_by_id(db, module_id, college_id)
        query = select(ModuleQuestion).where(ModuleQuestion.module_id == module_id)
        if type:
            query = query.where(ModuleQuestion.type == type)
        if difficulty:
            query = query.where(ModuleQuestion.difficulty == difficulty)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        questions = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "questions": questions}

    # ── Delete question ───────────────────────────────────────────
    async def delete_question(
        self,
        db: AsyncSession,
        module_id: str,
        question_id: str,
        college_id: uuid.UUID,
    ) -> dict:
        await self.get_by_id(db, module_id, college_id)
        question = (await db.execute(
            select(ModuleQuestion).where(
                ModuleQuestion.id == question_id,
                ModuleQuestion.module_id == module_id,
            )
        )).scalar_one_or_none()
        if not question:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        await db.delete(question)
        await db.commit()
        return {"message": "Question deleted successfully."}

module_service = ModuleService()