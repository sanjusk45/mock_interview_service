# app/routes/upload.py
from fastapi import APIRouter, UploadFile, File, Depends
from fastapi.staticfiles import StaticFiles
from app.utils.file_upload_utils import save_file, delete_file
from app.dependencies.auth_dependencies import require_college_admin

router = APIRouter(prefix="/upload", tags=["File Upload"])

# POST /api/upload/topic  ← upload reference file for a topic
@router.post("/topic")
async def upload_topic_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    metadata = await save_file(file, folder="topics")
    return {
        "message": "File uploaded successfully.",
        **metadata,
    }

# POST /api/upload/question  ← upload reference file for a question
@router.post("/question")
async def upload_question_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    metadata = await save_file(file, folder="questions")
    return {
        "message": "File uploaded successfully.",
        **metadata,
    }

# POST /api/upload/module  ← upload file for module question import
@router.post("/module")
async def upload_module_file(
    file: UploadFile = File(...),
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    metadata = await save_file(file, folder="modules")
    return {
        "message": "File uploaded successfully.",
        **metadata,
    }

# DELETE /api/upload  ← delete file from storage
@router.delete("")
async def delete_uploaded_file(
    storage_key: str,
    current_user: dict = Depends(require_college_admin),    # 🔒 JWT
):
    delete_file(storage_key)
    return {"message": "File deleted successfully."}