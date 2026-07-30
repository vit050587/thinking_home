"""
Роутер для загрузки планов квартир и их анализа.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_session, Project
from app.models.schemas import ProjectResponse, QuestionnaireAnswers
from app.services.plan_analyzer import analyze_floor_plan, save_uploaded_image

router = APIRouter()


@router.post("/upload", response_model=ProjectResponse)
async def upload_plan(
    file: UploadFile = File(...),
    title: str = Form("Мой проект"),
    session: AsyncSession = Depends(get_session),
):
    """Загрузка плана квартиры и его анализ."""
    # Проверка формата
    allowed_types = ["image/jpeg", "image/png", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Неподдерживаемый формат. Допустимы: {', '.join(allowed_types)}",
        )

    # Сохраняем файл
    file_bytes = await file.read()
    image_path = await save_uploaded_image(file_bytes, file.filename or "plan.jpg")

    # Анализируем план
    analysis = await analyze_floor_plan(image_path)

    # Создаём проект
    project = Project(
        title=title,
        image_path=image_path,
        rooms=analysis["rooms"],
        total_area=analysis["total_area"],
    )
    session.add(project)
    await session.commit()
    await session.refresh(project)

    return ProjectResponse(
        id=project.id,
        title=project.title,
        image_path=project.image_path,
        rooms=project.rooms,
        total_area=project.total_area,
        residents=project.residents,
        budget_level=project.budget_level,
        selected_package=project.selected_package,
        selected_devices=project.selected_devices or [],
        created_at=project.created_at.isoformat() if project.created_at else "",
    )


@router.post("/{project_id}/questions", response_model=ProjectResponse)
async def submit_questions(
    project_id: int,
    answers: QuestionnaireAnswers,
    session: AsyncSession = Depends(get_session),
):
    """Сохранение ответов на вопросы."""
    result = await session.get(Project, project_id)
    if not result:
        raise HTTPException(status_code=404, detail="Проект не найден")

    result.residents = answers.residents
    result.has_children = answers.has_children
    result.has_elderly = answers.has_elderly
    result.internet_provider = answers.internet_provider
    result.voice_control = answers.voice_control
    result.budget_level = answers.budget_level
    result.selected_devices = answers.selected_devices or []

    await session.commit()
    await session.refresh(result)

    return ProjectResponse(
        id=result.id,
        title=result.title,
        image_path=result.image_path,
        rooms=result.rooms,
        total_area=result.total_area,
        residents=result.residents,
        budget_level=result.budget_level,
        selected_package=result.selected_package,
        selected_devices=result.selected_devices or [],
        created_at=result.created_at.isoformat() if result.created_at else "",
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Получить данные проекта."""
    result = await session.get(Project, project_id)
    if not result:
        raise HTTPException(status_code=404, detail="Проект не найден")

    return ProjectResponse(
        id=result.id,
        title=result.title,
        image_path=result.image_path,
        rooms=result.rooms,
        total_area=result.total_area,
        residents=result.residents,
        budget_level=result.budget_level,
        selected_package=result.selected_package,
        selected_devices=result.selected_devices or [],
        created_at=result.created_at.isoformat() if result.created_at else "",
    )


@router.get("/")
async def list_projects(
    session: AsyncSession = Depends(get_session),
):
    """Список всех проектов (упрощённо, без авторизации)."""
    from sqlalchemy import select
    result = await session.execute(select(Project).order_by(Project.created_at.desc()))
    projects = result.scalars().all()
    return [
        ProjectResponse(
            id=p.id,
            title=p.title,
            image_path=p.image_path,
            rooms=p.rooms,
            total_area=p.total_area,
            residents=p.residents,
            budget_level=p.budget_level,
            selected_package=p.selected_package,
            selected_devices=p.selected_devices or [],
            created_at=p.created_at.isoformat() if p.created_at else "",
        )
        for p in projects
    ]