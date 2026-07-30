"""
Роутер для генерации пакетов умного дома.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_session, Project, PackageResult
from app.models.schemas import (
    PackageResponse, PackagesListResponse, RoomPackage, DeviceItem, ScenarioItem,
)
from app.services.package_generator import generate_packages

router = APIRouter()


@router.post("/generate/{project_id}", response_model=PackagesListResponse)
async def generate_project_packages(
    project_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Сгенерировать 3 пакета для проекта."""
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")

    # Подготавливаем данные для генератора
    rooms = project.rooms or []
    answers = {
        "residents": project.residents or 1,
        "has_children": project.has_children or False,
        "has_elderly": project.has_elderly or False,
        "internet_provider": project.internet_provider or "",
        "voice_control": project.voice_control if project.voice_control is not None else True,
        "budget_level": project.budget_level or "economy",
        "selected_devices": project.selected_devices or [],
    }

    # Генерируем пакеты
    packages = generate_packages(rooms, answers)

    # Сохраняем в БД
    response_packages = []
    for pkg in packages:
        # Удаляем старые результаты для этого пакета
        # (в реальном проекте — обновление)
        pkg_result = PackageResult(
            project_id=project_id,
            package_name=pkg["package_name"],
            package_title=pkg["package_title"],
            total_price=pkg["total_price"],
            rooms_data=pkg["rooms_data"],
            scenarios=pkg["scenarios"],
        )
        session.add(pkg_result)
        await session.flush()

        # Конвертируем в response
        response_packages.append(_package_to_response(pkg_result))

    await session.commit()

    return PackagesListResponse(
        project_id=project_id,
        packages=response_packages,
    )


@router.get("/{project_id}", response_model=PackagesListResponse)
async def get_project_packages(
    project_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Получить сгенерированные пакеты для проекта."""
    from sqlalchemy import select
    result = await session.execute(
        select(PackageResult).where(PackageResult.project_id == project_id)
    )
    packages = result.scalars().all()

    if not packages:
        raise HTTPException(status_code=404, detail="Пакеты ещё не сгенерированы. Сначала вызовите POST /api/packages/generate/{project_id}")

    return PackagesListResponse(
        project_id=project_id,
        packages=[_package_to_response(p) for p in packages],
    )


@router.post("/select/{project_id}")
async def select_package(
    project_id: int,
    package_name: str,
    session: AsyncSession = Depends(get_session),
):
    """Выбрать пакет для проекта."""
    project = await session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")

    valid_names = ["base", "comfort", "premium"]
    if package_name not in valid_names:
        raise HTTPException(status_code=400, detail=f"Неверное имя пакета. Допустимы: {', '.join(valid_names)}")

    project.selected_package = package_name
    await session.commit()

    return {"status": "ok", "selected_package": package_name}


def _package_to_response(pkg: PackageResult) -> PackageResponse:
    """Конвертация ORM-объекта в Pydantic-схему."""
    rooms_data = []
    for room in (pkg.rooms_data or []):
        devices = []
        for d in (room.get("devices") or []):
            devices.append(DeviceItem(
                name=d.get("name", ""),
                description=d.get("description", ""),
                price=d.get("price", 0),
                quantity=d.get("quantity", 1),
            ))
        rooms_data.append(RoomPackage(
            room_name=room.get("room_name", ""),
            devices=devices,
            room_total=room.get("room_total", 0.0),
            is_service=room.get("is_service", False),
        ))

    scenarios = []
    for s in (pkg.scenarios or []):
        scenarios.append(ScenarioItem(
            name=s.get("name", ""),
            description=s.get("description", ""),
        ))

    return PackageResponse(
        id=pkg.id,
        package_name=pkg.package_name,
        package_title=pkg.package_title,
        total_price=pkg.total_price,
        rooms_data=rooms_data,
        scenarios=scenarios,
    )