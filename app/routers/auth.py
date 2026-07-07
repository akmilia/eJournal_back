from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/auth", tags=["auth"]) 
from app.models.auth import LoginRequest, TokenResponse, RegisterRequest
from app.services.auth_service import authenticate_user, create_access_token, register_user

@router.post("/register", response_model=TokenResponse)
async def register(request: RegisterRequest):
    teacher = await register_user(
        full_name=request.full_name,
        email=request.email,
        password=request.password,
        department=request.department
    )
    # После регистрации сразу выдаём токен
    access_token = create_access_token(data={"sub": str(teacher["id"])})
    return TokenResponse(access_token=access_token)

@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    teacher = await authenticate_user(request.email, request.password)
    if not teacher:
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    access_token = create_access_token(data={"sub": str(teacher["id"])})
    return TokenResponse(access_token=access_token)