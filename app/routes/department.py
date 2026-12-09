# app/routes/department.py
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.schemas.department_schema import DepartmentCreateRequest, DepartmentResponse, DepartmentListResponse
from app.services.department_service import department_service
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/departments", tags=["Departments"])

# POST /api/departments  ← college admin only
@router.post("", response_model=DepartmentResponse, status_code=201)
async def create_department(
    data: DepartmentCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await department_service.create(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        data=data,
    )

# GET /api/departments  ← college admin only
@router.get("", response_model=DepartmentListResponse)
async def list_departments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await department_service.get_all(
        db,
        college_id=uuid.UUID(current_user["sub"]),
        skip=skip,
        limit=limit,
    )

# GET /api/departments/public?college_id=...  ← public, no auth
# Used by the student registration form (runs before login) to list the
# departments for whichever college the student picked. Must stay above
# "/{department_id}" below or FastAPI will try to parse "public" as a
# department_id.
@router.get("/public", response_model=DepartmentListResponse)
async def list_departments_public(
    college_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    return await department_service.get_all(
        db,
        college_id=uuid.UUID(college_id),
        skip=0,
        limit=200,
    )

# GET /api/departments/{department_id}  ← college admin only
@router.get("/{department_id}", response_model=DepartmentResponse)
async def get_department(
    department_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await department_service.get_by_id(
        db,
        department_id=department_id,
        college_id=uuid.UUID(current_user["sub"]),
    )

# DELETE /api/departments/{department_id}  ← college admin only
@router.delete("/{department_id}")
async def delete_department(
    department_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    return await department_service.delete(
        db,
        department_id=department_id,
        college_id=uuid.UUID(current_user["sub"]),
    )