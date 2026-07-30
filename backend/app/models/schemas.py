"""
Pydantic схемы для API SmartPlan AI.
"""
from typing import Optional
from pydantic import BaseModel, EmailStr


# ─── Пользователь ───────────────────────────────────────────────
class UserCreate(BaseModel):
    email: str
    password: str
    name: Optional[str] = None


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    name: Optional[str] = None
    is_pro: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ─── Доступные категории устройств для выбора ──────────────────
AVAILABLE_DEVICE_CATEGORIES = {
    "lighting": "Умное освещение",
    "voice_control": "Голосовое управление",
    "security_cameras": "Камеры видеонаблюдения",
    "water_leak": "Датчики протечки воды",
    "smoke_detector": "Датчики дыма",
    "smart_sockets": "Умные розетки",
    "curtain_control": "Управление шторами",
    "climate_control": "Климат-контроль",
    "multirum_audio": "Мультирум-аудио",
    "energy_management": "Энергоменеджмент",
    "ir_control": "Управление техникой (ИК)",
    "smart_locks": "Умные замки",
}


# ─── Вопросы (Questionnaire) ───────────────────────────────────
class QuestionnaireAnswers(BaseModel):
    residents: int = 1
    has_children: bool = False
    has_elderly: bool = False
    internet_provider: str = ""
    voice_control: bool = True
    budget_level: str = "economy"  # economy | comfort | premium
    selected_devices: list[str] = []  # ключи из AVAILABLE_DEVICE_CATEGORIES


# ─── План / Проект ─────────────────────────────────────────────
class ProjectCreate(BaseModel):
    title: Optional[str] = "Мой проект"


class ProjectResponse(BaseModel):
    id: int
    title: str
    image_path: Optional[str] = None
    rooms: list = []
    total_area: float = 0.0
    residents: int = 1
    budget_level: str = "economy"
    selected_package: Optional[str] = None
    selected_devices: list[str] = []
    created_at: str

    class Config:
        from_attributes = True


# ─── Пакеты ────────────────────────────────────────────────────
class DeviceItem(BaseModel):
    name: str
    description: str
    price: float
    quantity: int = 1


class RoomPackage(BaseModel):
    room_name: str
    devices: list[DeviceItem] = []
    room_total: float = 0.0
    is_service: bool = False  # True для служебных секций (монтаж, безопасность и т.п.)


class ScenarioItem(BaseModel):
    name: str
    description: str


class PackageResponse(BaseModel):
    id: int
    package_name: str
    package_title: str
    total_price: float
    rooms_data: list[RoomPackage] = []
    scenarios: list[ScenarioItem] = []

    class Config:
        from_attributes = True


class PackagesListResponse(BaseModel):
    project_id: int
    packages: list[PackageResponse] = []


class PackageSelect(BaseModel):
    package_name: str  # base | comfort | premium