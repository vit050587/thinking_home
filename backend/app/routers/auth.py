"""
Роутер для аутентификации пользователей.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import hashlib
import uuid

from app.models.database import get_session, User
from app.models.schemas import UserCreate, UserLogin, UserResponse, TokenResponse

router = APIRouter()


def _hash_password(password: str) -> str:
    """Хеширование пароля."""
    salt = "smartplan_ai_salt"  # в продакшене — random salt + bcrypt
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


def _generate_token() -> str:
    return uuid.uuid4().hex


@router.post("/register", response_model=TokenResponse)
async def register(data: UserCreate, session: AsyncSession = Depends(get_session)):
    """Регистрация нового пользователя."""
    # Проверяем, что email не занят
    result = await session.execute(select(User).where(User.email == data.email))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Email уже зарегистрирован")

    user = User(
        email=data.email,
        password_hash=_hash_password(data.password),
        name=data.name or data.email.split("@")[0],
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    return TokenResponse(
        access_token=_generate_token(),
        user=UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            is_pro=user.is_pro,
        ),
    )


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, session: AsyncSession = Depends(get_session)):
    """Вход в систему."""
    result = await session.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()
    if not user or user.password_hash != _hash_password(data.password):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    return TokenResponse(
        access_token=_generate_token(),
        user=UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            is_pro=user.is_pro,
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user_id: int = 0, session: AsyncSession = Depends(get_session)):
    """Получить данные текущего пользователя (упрощённо)."""
    if not user_id:
        raise HTTPException(status_code=401, detail="Не авторизован")
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        is_pro=user.is_pro,
    )