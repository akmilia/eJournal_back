from fastapi import APIRouter, HTTPException, status
from app.models.auth import LoginRequest, TokenResponse
from app.services.auth_service import authenticate_user, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    teacher = await authenticate_user(request.email, request.password)
    if not teacher:
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    access_token = create_access_token(data={"sub": str(teacher["id"])})
    return TokenResponse(access_token=access_token)