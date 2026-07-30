"""
Модели данных SmartPlan AI.
"""
import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, DateTime,
    ForeignKey, JSON, Boolean, create_engine
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

DATABASE_URL = "sqlite+aiosqlite:///./smartplan.db"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()


async def init_db():
    """Создаём таблицы при старте."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


# ─── Пользователь ───────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=True)
    is_pro = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    projects = relationship("Project", back_populates="user")


# ─── Проект (загруженный план квартиры) ────────────────────────
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(255), default="Мой проект")

    # Загруженный файл
    image_path = Column(String(512), nullable=True)

    # Результаты анализа плана (JSON)
    rooms = Column(JSON, default=list)       # список комнат
    total_area = Column(Float, default=0.0)
    has_windows = Column(JSON, default=list)
    has_doors = Column(JSON, default=list)

    # Ответы на вопросы
    residents = Column(Integer, default=1)   # сколько человек
    has_children = Column(Boolean, default=False)
    has_elderly = Column(Boolean, default=False)
    internet_provider = Column(String(100), default="")
    voice_control = Column(Boolean, default=True)
    budget_level = Column(String(20), default="economy")  # economy | comfort | premium
    selected_devices = Column(JSON, default=list)  # выбранные пользователем категории устройств

    # Выбранный пакет
    selected_package = Column(String(50), default=None)

    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="projects")
    package_results = relationship("PackageResult", back_populates="project")


# ─── Результат генерации пакета ────────────────────────────────
class PackageResult(Base):
    __tablename__ = "package_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    package_name = Column(String(50), nullable=False)    # base | comfort | premium
    package_title = Column(String(255), nullable=False)
    total_price = Column(Float, default=0.0)
    rooms_data = Column(JSON, default=list)   # список комнат с оборудованием
    scenarios = Column(JSON, default=list)    # сценарии
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="package_results")