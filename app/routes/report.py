# app/routes/report.py
import os
import uuid
from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.database import get_db
from app.utils.file_upload_utils import UPLOAD_DIR
from app.schemas.report_schema import ReportGenerateRequest, ReportResponse, ReportListResponse
from app.services.report_service import report_service
from app.dependencies.auth_dependencies import require_super_admin

router = APIRouter(prefix="/reports", tags=["Reports"])

# GET /api/reports  ← super admin only
@router.get("", response_model=ReportListResponse)
async def list_reports(
    type: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),     # 🔒 JWT
):
    return await report_service.list_reports(db, type=type, skip=skip, limit=limit)

# POST /api/reports  ← super admin only. Generates synchronously (report
# builders are all fast aggregation queries) and returns the finished row —
# no polling needed on the frontend, "status" stays for UI parity /
# future async generation.
@router.post("", response_model=ReportResponse, status_code=201)
async def generate_report(
    data: ReportGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),     # 🔒 JWT
):
    return await report_service.generate_report(
        db,
        report_type=data.type,
        name=data.name,
        generated_by=int(current_user["sub"]),
    )

# GET /api/reports/{report_id}/download  ← super admin only
# Deliberately NOT served through the public /uploads static mount — these
# files can contain billing/revenue figures, so downloads go through the
# same JWT guard as everything else in this router.
@router.get("/{report_id}/download")
async def download_report(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),     # 🔒 JWT
):
    report = await report_service.get_report(db, report_id)
    if report.status != "Ready" or not report.storage_key:
        raise HTTPException(status_code=409, detail=f"Report is not ready (status: {report.status}).")

    file_path = os.path.join(UPLOAD_DIR, report.storage_key)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Report file missing from storage.")

    safe_name = report.name.replace("/", "_")
    return FileResponse(
        file_path,
        media_type="text/csv",
        filename=f"{safe_name}.{report.format}",
    )

# DELETE /api/reports/{report_id}  ← super admin only
@router.delete("/{report_id}")
async def delete_report(
    report_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(require_super_admin),     # 🔒 JWT
):
    await report_service.delete_report(db, report_id)
    return {"message": "Report deleted successfully."}