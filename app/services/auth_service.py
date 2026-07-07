import hashlib
from jose import jwt
from datetime import datetime, timedelta
from app.config import settings
from app.repositories import teacher_repo
from fastapi import HTTPException, status


async def register_user(full_name: str, email: str, password: str, department: str | None = None):
    # Проверяем, существует ли уже такой email
    existing = await teacher_repo.get_teacher_by_email(email)
    if existing:
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    
    # Хэшируем пароль
    password_hash = hashlib.md5(password.encode()).hexdigest()
    
    # Создаём преподавателя
    teacher = await teacher_repo.create_teacher(full_name, email, password_hash, department)
    if not teacher:
        raise HTTPException(status_code=500, detail="Ошибка при создании пользователя")
    
    return dict(teacher) 

async def authenticate_user(email: str, password: str):
    teacher = await teacher_repo.get_teacher_by_email(email)
    if not teacher:
        return None
    password_hash = hashlib.md5(password.encode()).hexdigest()
    if teacher["password_hash"] != password_hash:
        return None
    return teacher

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt