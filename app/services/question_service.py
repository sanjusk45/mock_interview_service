# app/services/question_service.py
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.question_model import Question
from app.models.topic_model import Topic
from app.models.domain_model import Domain
from app.schemas.question_schema import (
    QuestionCreateRequest,
    QuestionUpdateRequest,
    QuestionAttachmentUpdate,
    McqOption,
)
from app.utils.file_reader_utils import extract_text, UnsupportedFileType
from app.utils.question_extraction_utils import extract_questions_from_text

ALLOWED_TYPES = {"MCQ", "Voice", "Coding", "Conceptual", "Technical", "Design", "Behavioral"}
ALLOWED_DIFFICULTIES = {"Easy", "Medium", "Hard"}

class QuestionService:

    # ── Internal: keep cached counters on Topic/Domain in sync ─────
    async def _bump_counts(self, db: AsyncSession, topic_id: uuid.UUID, delta: int) -> None:
        topic = (await db.execute(
            select(Topic).where(Topic.id == topic_id)
        )).scalar_one_or_none()
        if not topic:
            return
        topic.questions_count = max(0, (topic.questions_count or 0) + delta)

        domain = (await db.execute(
            select(Domain).where(Domain.id == topic.domain_id)
        )).scalar_one_or_none()
        if domain:
            domain.questions_count = max(0, (domain.questions_count or 0) + delta)

    # ── Create ────────────────────────────────────────────────────
    async def create(
        self,
        db: AsyncSession,
        topic_id: uuid.UUID,
        data: QuestionCreateRequest,
    ) -> Question:
        if data.type not in ALLOWED_TYPES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid type. Allowed: {ALLOWED_TYPES}")
        if data.difficulty not in ALLOWED_DIFFICULTIES:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid difficulty. Allowed: {ALLOWED_DIFFICULTIES}")

        if data.type == "MCQ":
            if not data.options or len(data.options) < 2:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MCQ questions require at least 2 options.")
            valid_ids = {opt.id for opt in data.options}
            if not data.correct_option or data.correct_option not in valid_ids:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="correct_option must match one of the provided option ids.")

        question = Question(
            topic_id=topic_id,
            text=data.text,
            type=data.type,
            difficulty=data.difficulty,
            # NOTE: these were previously omitted here, so MCQ options and
            # the correct answer were silently discarded on save — the
            # question would later show up during interviews with no
            # options (or, if the frontend cached the last question's
            # options as a fallback, the wrong ones), which is what showed
            # up as "questions mixed up" for students.
            options=[opt.model_dump() for opt in data.options] if data.type == "MCQ" and data.options else None,
            correct_option=data.correct_option if data.type == "MCQ" else None,
            answer=data.answer,
        )
        db.add(question)
        await self._bump_counts(db, topic_id, +1)
        await db.commit()
        await db.refresh(question)
        return question

    # ── Bulk create (file import) ─────────────────────────────────
    async def bulk_create(
        self,
        db: AsyncSession,
        topic_id: uuid.UUID,
        questions: list[QuestionCreateRequest],
    ) -> dict:
        rows = []
        errors: list[str] = []
        for i, q in enumerate(questions):
            q_type = q.type if q.type in ALLOWED_TYPES else "MCQ"
            difficulty = q.difficulty if q.difficulty in ALLOWED_DIFFICULTIES else "Easy"

            options = None
            correct_option = None
            if q_type == "MCQ":
                if not q.options or len(q.options) < 2:
                    errors.append(f"Row {i + 1}: MCQ questions require at least 2 options — skipped.")
                    continue
                valid_ids = {opt.id for opt in q.options}
                if not q.correct_option or q.correct_option not in valid_ids:
                    errors.append(f"Row {i + 1}: correct_option missing/invalid — skipped.")
                    continue
                # These are the two fields the previous version forgot to
                # persist, which is why MCQ options went missing (or
                # appeared mixed up) once questions reached the interview.
                options = [opt.model_dump() for opt in q.options]
                correct_option = q.correct_option

            rows.append(Question(
                topic_id=topic_id,   # every row is explicitly pinned to this topic, never inferred
                text=q.text,
                type=q_type,
                difficulty=difficulty,
                options=options,
                correct_option=correct_option,
                # Reference/expected answer (a sample solution for Coding,
                # a model answer for Voice) — previously never read here at
                # all, so it was extracted from the uploaded file and then
                # thrown away before it ever reached the database.
                answer=q.answer,
            ))

        db.add_all(rows)
        if rows:
            await self._bump_counts(db, topic_id, +len(rows))
        await db.commit()
        return {
            "message": f"{len(rows)} questions added successfully.",
            "added": len(rows),
            "skipped": len(errors),
            "errors": errors,
        }

    # ── Bulk create from an uploaded file (AI extraction agent) ────
    async def bulk_create_from_file(
        self,
        db: AsyncSession,
        topic_id: uuid.UUID,
        filename: str,
        file_bytes: bytes,
        question_type: str,
    ) -> dict:
        """
        Reads an uploaded question-bank file (.txt/.pdf/.docx), runs it
        through the AI extraction agent to get structured questions, then
        creates them via the existing bulk_create() — so counts on
        Topic/Domain stay in sync exactly like any other bulk import.
        """
        if question_type not in {"MCQ", "Voice", "Coding"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="question_type must be one of: MCQ, Voice, Coding",
            )

        try:
            raw_text = extract_text(filename, file_bytes)
        except UnsupportedFileType as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

        extracted = extract_questions_from_text(raw_text, question_type)
        if not extracted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No usable questions could be extracted from this file.",
            )

        questions = [
            QuestionCreateRequest(
                text=item["text"],
                type=item["type"],
                difficulty=item["difficulty"],
                options=[McqOption(**opt) for opt in item["options"]] if item.get("options") else None,
                correct_option=item.get("correct_option"),
                answer=item.get("answer"),
            )
            for item in extracted
        ]
        return await self.bulk_create(db, topic_id=topic_id, questions=questions)

    # ── List (scoped to topic) ────────────────────────────────────
    async def get_all(
        self,
        db: AsyncSession,
        topic_id: uuid.UUID,
        type: str | None = None,
        difficulty: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> dict:
        query = select(Question).where(Question.topic_id == topic_id)
        if type:
            query = query.where(Question.type == type)
        if difficulty:
            query = query.where(Question.difficulty == difficulty)
        total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
        questions = (await db.execute(query.offset(skip).limit(limit))).scalars().all()
        return {"total": total, "questions": questions}

    # ── Get by ID ─────────────────────────────────────────────────
    async def get_by_id(
        self,
        db: AsyncSession,
        question_id: str,
        topic_id: uuid.UUID,
    ) -> Question:
        question = (await db.execute(
            select(Question).where(
                Question.id == question_id,
                Question.topic_id == topic_id,
            )
        )).scalar_one_or_none()
        if not question:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        return question

    # ── Update ────────────────────────────────────────────────────
    async def update(
        self,
        db: AsyncSession,
        question_id: str,
        topic_id: uuid.UUID,
        data: QuestionUpdateRequest,
    ) -> Question:
        question = await self.get_by_id(db, question_id, topic_id)
        for field, value in data.model_dump(exclude_none=True).items():
            setattr(question, field, value)
        await db.commit()
        await db.refresh(question)
        return question

    # ── Update attachment ─────────────────────────────────────────
    async def update_attachment(
        self,
        db: AsyncSession,
        question_id: str,
        topic_id: uuid.UUID,
        data: QuestionAttachmentUpdate,
    ) -> Question:
        question = await self.get_by_id(db, question_id, topic_id)
        question.attachment_name = data.attachment_name
        question.attachment_url = data.attachment_url
        question.attachment_storage_key = data.attachment_storage_key
        question.attachment_mime_type = data.attachment_mime_type
        question.attachment_size_bytes = data.attachment_size_bytes
        await db.commit()
        await db.refresh(question)
        return question

    # ── Delete ────────────────────────────────────────────────────
    async def delete(
        self,
        db: AsyncSession,
        question_id: str,
        topic_id: uuid.UUID,
    ) -> dict:
        question = await self.get_by_id(db, question_id, topic_id)
        await db.delete(question)
        await self._bump_counts(db, topic_id, -1)
        await db.commit()
        return {"message": "Question deleted successfully."}

    # ── Bulk delete ───────────────────────────────────────────────
    async def bulk_delete(
        self,
        db: AsyncSession,
        topic_id: uuid.UUID,
        question_ids: list[str],
    ) -> dict:
        removed = 0
        for qid in question_ids:
            q = (await db.execute(
                select(Question).where(Question.id == qid, Question.topic_id == topic_id)
            )).scalar_one_or_none()
            if q:
                await db.delete(q)
                removed += 1
        if removed:
            await self._bump_counts(db, topic_id, -removed)
        await db.commit()
        return {"message": f"{removed} questions deleted."}

question_service = QuestionService()