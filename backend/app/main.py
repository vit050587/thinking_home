"""
SmartPlan AI — SaaS-сервис для планирования умного дома.
Главный модуль FastAPI приложения.
"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.models.database import init_db
from app.routers import auth, plans, packages, pricing


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация БД при старте."""
    await init_db()
    yield


app = FastAPI(
    title="SmartPlan AI",
    description="SaaS-планировщик умного дома: загрузите план — получите смету и сценарии",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — разрешаем запросы с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Статические файлы (загруженные планы)
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Роутеры
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(plans.router, prefix="/api/plans", tags=["plans"])
app.include_router(packages.router, prefix="/api/packages", tags=["packages"])
app.include_router(pricing.router, prefix="/api/pricing", tags=["pricing"])


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "SmartPlan AI", "version": "1.0.0"}
