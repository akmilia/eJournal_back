from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError
from app.config import settings
from app.repositories import teacher_repo

security = HTTPBearer()

async def get_current_teacher(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        teacher_id = payload.get("sub")
        if teacher_id is None:
            raise HTTPException(status_code=401, detail="Неверный токен")
    except JWTError:
        raise HTTPException(status_code=401, detail="Неверный токен")
    teacher = await teacher_repo.get_teacher_by_id(int(teacher_id))
    if teacher is None:
        raise HTTPException(status_code=401, detail="Пользователь не найден")
    return int(teacher_id)