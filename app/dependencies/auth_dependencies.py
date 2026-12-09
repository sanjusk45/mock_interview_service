# app/dependencies/auth_dependencies.py
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.utils.auth_utils import decode_token

bearer_scheme = HTTPBearer()

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    return decode_token(credentials.credentials)

def require_super_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Super admin access only.")
    return current_user

def require_college_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "COLLEGE_ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="College admin access only.")
    return current_user

def require_student(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "STUDENT":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Student access only.")
    return current_user

def require_college_or_super_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") not in ("ADMIN", "COLLEGE_ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access only.")
    return current_user