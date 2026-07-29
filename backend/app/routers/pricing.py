"""
Роутер для получения информации о ценах и каталоге.
"""
from fastapi import APIRouter
from app.utils.pricing import DEVICE_CATALOG, INSTALLATION_PRICES

router = APIRouter()


@router.get("/catalog")
async def get_catalog():
    """Получить каталог всех устройств с ценами."""
    return {
        "devices": DEVICE_CATALOG,
        "installation": INSTALLATION_PRICES,
    }


@router.get("/packages/templates")
async def get_package_templates():
    """Получить шаблоны пакетов."""
    from app.services.package_generator import PACKAGE_TEMPLATES
    return PACKAGE_TEMPLATES