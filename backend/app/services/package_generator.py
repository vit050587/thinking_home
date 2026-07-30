"""
Генератор трёх пакетов умного дома на основе распознанных комнат и выбора пользователя.

Каждый пакет (base, comfort, premium) строится для ОДНОГО И ТОГО ЖЕ объекта (квартиры/дома).
Разница между пакетами — в количестве, качестве и сложности оборудования.

Если пользователь выбрал конкретные категории устройств, они включаются ВО ВСЕ пакеты,
а сервис дополняет их остальным оборудованием по своему усмотрению.
"""
from app.utils.pricing import DEVICE_CATALOG, INSTALLATION_PRICES

# ─── Маппинг: категория устройства → ключи в каталоге ──────────
CATEGORY_DEVICE_MAP = {
    "lighting": ["smart_bulb", "smart_bulb_warm", "led_strip", "motion_sensor"],
    "voice_control": ["yandex_mini", "yandex_midi"],
    "security_cameras": ["camera_indoor", "camera_outdoor"],
    "water_leak": ["water_leak_sensor", "water_valve"],
    "smoke_detector": ["smoke_sensor"],
    "smart_sockets": ["smart_socket"],
    "curtain_control": ["curtain_drive", "curtain_rail"],
    "climate_control": ["temp_sensor", "co2_sensor", "smart_vent", "humidifier"],
    "multirum_audio": ["multirum_amp", "speaker_inwall"],
    "energy_management": ["smart_meter", "smart_boiler_switch"],
    "ir_control": ["ir_blaster"],
    "smart_locks": ["door_sensor", "kinetic_switch"],
}

# ─── Шаблоны пакетов ───────────────────────────────────────────
PACKAGE_TEMPLATES = {
    "base": {
        "name": "base",
        "title": "Базовый Уют",
        "description": "Базовый набор: свет по датчикам, розетки с управлением, голосовой помощник",
        "price_label": "от 50 000 ₽",
    },
    "comfort": {
        "name": "comfort",
        "title": "Комфорт+",
        "description": "Средний уровень: шторы, камеры, климат-контроль, CO2-датчики, адаптивный свет",
        "price_label": "от 200 000 ₽",
    },
    "premium": {
        "name": "premium",
        "title": "Премиум AI-дом",
        "description": "Полная автоматизация: AI-предиктор, мультирум, энергоменеджмент, безопасность",
        "price_label": "от 600 000 ₽",
    },
}


def generate_packages(rooms: list, answers: dict) -> list:
    """
    Генерирует 3 пакета на основе:
    - rooms: список распознанных комнат с их характеристиками
    - answers: ответы на вопросы пользователя + выбранные устройства
    
    Возвращает список пакетов с комнатами, устройствами и сценариями.
    """
    # Параметры пользователя
    residents = answers.get("residents", 1)
    has_children = answers.get("has_children", False)
    has_elderly = answers.get("has_elderly", False)
    voice_control = answers.get("voice_control", True)
    budget = answers.get("budget_level", "economy")
    selected_devices = answers.get("selected_devices", []) or []

    # Определяем типы комнат
    room_types = _get_room_types(rooms)
    
    # Генерируем три пакета
    base_pkg = _generate_base_package(room_types, selected_devices, voice_control, has_children, has_elderly, residents, budget)
    comfort_pkg = _generate_comfort_package(room_types, selected_devices, voice_control, has_children, has_elderly, residents, budget)
    premium_pkg = _generate_premium_package(room_types, selected_devices, voice_control, has_children, has_elderly, residents, budget)
    
    return [base_pkg, comfort_pkg, premium_pkg]


def _get_room_types(rooms: list) -> dict:
    """
    Извлекает типы комнат из распознанного списка.
    Возвращает словарь с флагами наличия каждого типа.
    """
    room_names = [r.get("name", "").lower() for r in rooms]
    room_types = [r.get("type", "").lower() for r in rooms]
    
    return {
        "has_living": any("гости" in r or "living" in r or "hall" in r or "зал" in r for r in room_names) or "living" in room_types,
        "has_bedroom": any("спаль" in r or "bed" in r for r in room_names) or "bedroom" in room_types,
        "has_kitchen": any("кух" in r or "kitchen" in r for r in room_names) or "kitchen" in room_types,
        "has_bathroom": any("сануз" in r or "bath" in r or "ван" in r or "туал" in r or "wc" in r for r in room_names) or "bathroom" in room_types,
        "has_entrance": any("вход" in r or "entrance" in r or "коридор" in r or "hallway" in r or "прихож" in r for r in room_names) or "entrance" in room_types,
        "has_children_room": any("детск" in r or "child" in r or "nursery" in r for r in room_names) or "bedroom" in room_types,
        "has_balcony": any("балкон" in r or "balcony" in r for r in room_names) or "balcony" in room_types,
        "has_storage": any("клад" in r or "storage" in r or "store" in r for r in room_names) or "storage" in room_types,
        # Оригинальные комнаты для детального подбора
        "rooms": rooms,
    }


def _get_devices_for_category(category: str, level: str = "base") -> list[dict]:
    """
    Возвращает список устройств для заданной категории и уровня пакета.
    """
    device_keys = CATEGORY_DEVICE_MAP.get(category, [])
    result = []
    
    for key in device_keys:
        device_info = DEVICE_CATALOG.get(key)
        if device_info:
            result.append({
                "key": key,
                "name": device_info["name"],
                "description": device_info["description"],
                "price": device_info["price"],
                "quantity": 1,
            })
    
    return result


def _ensure_user_selected_devices(rooms_data: list, selected_devices: list[str], level: str) -> list:
    """
    Проверяет, что все выбранные пользователем устройства присутствуют в пакете.
    Если какого-то устройства нет — добавляет его в соответствующую комнату.
    """
    # Категории, которые уже есть в пакете
    present_categories = set()
    for room in rooms_data:
        for device in room.get("devices", []):
            for cat, keys in CATEGORY_DEVICE_MAP.items():
                if device.get("key") in keys:
                    present_categories.add(cat)
    
    # Категории, которые нужно добавить
    missing = [d for d in selected_devices if d not in present_categories]
    
    for category in missing:
        devices = _get_devices_for_category(category, level)
        if not devices:
            continue
        
        # Определяем комнату для добавления
        if category == "lighting":
            _add_devices_to_room(rooms_data, "Гостиная", devices)
        elif category == "water_leak":
            _add_devices_to_room(rooms_data, "Кухня", devices)
        elif category == "security_cameras":
            _add_devices_to_room(rooms_data, "Прихожая" if rooms_data else "Гостиная", devices)
        elif category == "curtain_control":
            _add_devices_to_room(rooms_data, "Гостиная", devices)
        elif category == "climate_control":
            _add_devices_to_room(rooms_data, "Спальня", devices)
        elif category == "multirum_audio":
            _add_to_room_or_new(rooms_data, "Мультирум-аудио", devices, is_service=True)
        elif category == "energy_management":
            _add_to_room_or_new(rooms_data, "Энергоменеджмент", devices, is_service=True)
        elif category == "voice_control":
            _add_devices_to_room(rooms_data, "Гостиная", devices)
        elif category == "smart_sockets":
            _add_devices_to_room(rooms_data, "Гостиная", devices)
        elif category == "ir_control":
            _add_devices_to_room(rooms_data, "Гостиная", devices)
        elif category == "smoke_detector":
            _add_devices_to_room(rooms_data, "Кухня", devices)
        elif category == "smart_locks":
            _add_devices_to_room(rooms_data, "Входная зона", devices)
        else:
            _add_to_room_or_new(rooms_data, category, devices)
    
    return rooms_data


def _add_devices_to_room(rooms_data: list, room_name: str, devices: list):
    """Добавляет устройства в существующую комнату или создаёт новую."""
    for room in rooms_data:
        if room["room_name"] == room_name:
            for d in devices:
                # Проверяем, нет ли уже такого устройства
                existing = [x for x in room["devices"] if x["key"] == d["key"]]
                if not existing:
                    room["devices"].append(d)
                    room["room_total"] += d["price"] * d["quantity"]
            return
    
    # Комнаты нет — создаём
    _add_to_room_or_new(rooms_data, room_name, devices)


def _add_to_room_or_new(rooms_data: list, room_name: str, devices: list, is_service: bool = False):
    """Добавляет устройства в виде новой комнаты или в существующую."""
    # Проверяем, есть ли уже такая комната
    for room in rooms_data:
        if room["room_name"] == room_name:
            for d in devices:
                existing = [x for x in room["devices"] if x["key"] == d["key"]]
                if not existing:
                    room["devices"].append(d)
                    room["room_total"] += d["price"] * d["quantity"]
            return
    
    # Комнаты нет — создаём
    total = sum(d["price"] * d["quantity"] for d in devices)
    entry = {
        "room_name": room_name,
        "devices": devices,
        "room_total": total,
    }
    if is_service:
        entry["is_service"] = True
    rooms_data.append(entry)


# ═══════════════════════════════════════════════════════════════
#  ПАКЕТ №1: Базовый Уют
# ═══════════════════════════════════════════════════════════════
def _generate_base_package(room_types: dict, selected_devices: list, voice_control: bool,
                            has_children: bool, has_elderly: bool, residents: int, budget: str) -> dict:
    rooms_data = []
    total = 0.0
    
    # Входная зона (всегда)
    entrance_devices = [
        device("motion_sensor"),
        device("smart_bulb"),
    ]
    entrance_total = sum(d["price"] * d["quantity"] for d in entrance_devices)
    rooms_data.append({"room_name": "Входная зона", "devices": entrance_devices, "room_total": entrance_total})
    total += entrance_total
    
    # Гостиная
    if room_types.get("has_living"):
        living_devices = [device("smart_socket"), device("ir_blaster")]
        if voice_control:
            living_devices.append(device("yandex_mini"))
        if _should_include(selected_devices, "lighting"):
            living_devices.append(device("smart_bulb"))
        living_total = sum(d["price"] * d["quantity"] for d in living_devices)
        rooms_data.append({"room_name": "Гостиная", "devices": living_devices, "room_total": living_total})
        total += living_total
    
    # Кухня
    if room_types.get("has_kitchen"):
        kitchen_devices = [device("led_strip"), device("water_leak_sensor")]
        if _should_include(selected_devices, "water_leak"):
            kitchen_devices.append(device("water_valve"))
        kitchen_total = sum(d["price"] * d["quantity"] for d in kitchen_devices)
        rooms_data.append({"room_name": "Кухня", "devices": kitchen_devices, "room_total": kitchen_total})
        total += kitchen_total
    
    # Спальня
    if room_types.get("has_bedroom"):
        bedroom_devices = [device("smart_bulb_warm")]
        bedroom_total = sum(d["price"] * d["quantity"] for d in bedroom_devices)
        rooms_data.append({"room_name": "Спальня", "devices": bedroom_devices, "room_total": bedroom_total})
        total += bedroom_total
    
    # Санузел
    if room_types.get("has_bathroom"):
        bath_devices = [device("motion_sensor")]
        bath_total = sum(d["price"] * d["quantity"] for d in bath_devices)
        rooms_data.append({"room_name": "Санузел", "devices": bath_devices, "room_total": bath_total})
        total += bath_total
    
    # Если комнат не распознано — используем универсальный набор
    if not rooms_data:
        rooms_data = _default_base_rooms(voice_control)
        total = sum(r["room_total"] for r in rooms_data)
    
    # Добавляем выбранные пользователем устройства
    rooms_data = _ensure_user_selected_devices(rooms_data, selected_devices, "base")
    total = sum(r["room_total"] for r in rooms_data)
    
    # Сценарии
    base_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
    ]
    
    # Добавляем сценарии на основе выбранных устройств
    if _should_include(selected_devices, "security_cameras"):
        base_scenarios.append({"name": "Уход из дома", "description": "Всё выключено, камеры активированы"})
    if _should_include(selected_devices, "water_leak"):
        base_scenarios.append({"name": "Защита от протечек", "description": "Автоматическое перекрытие воды при обнаружении протечки"})
    
    return {
        "package_name": "base",
        "package_title": "Базовый Уют",
        "total_price": round(total, 2),
        "rooms_data": rooms_data,
        "scenarios": base_scenarios,
    }


# ═══════════════════════════════════════════════════════════════
#  ПАКЕТ №2: Комфорт+
# ═══════════════════════════════════════════════════════════════
def _generate_comfort_package(room_types: dict, selected_devices: list, voice_control: bool,
                               has_children: bool, has_elderly: bool, residents: int, budget: str) -> dict:
    rooms_data = []
    total = 0.0
    
    # Входная зона
    entrance_devices = [
        device("motion_sensor"),
        device("smart_bulb"),
        device("door_sensor"),
    ]
    entrance_total = sum(d["price"] * d["quantity"] for d in entrance_devices)
    rooms_data.append({"room_name": "Входная зона", "devices": entrance_devices, "room_total": entrance_total})
    total += entrance_total
    
    # Гостиная
    if room_types.get("has_living"):
        living_devices = [
            device("smart_socket", 2),
            device("ir_blaster"),
            device("curtain_drive"),
            device("co2_sensor"),
        ]
        if voice_control:
            living_devices.append(device("yandex_mini"))
        if _should_include(selected_devices, "lighting"):
            living_devices.append(device("smart_bulb"))
        if _should_include(selected_devices, "climate_control"):
            living_devices.append(device("humidifier"))
        living_total = sum(d["price"] * d["quantity"] for d in living_devices)
        rooms_data.append({"room_name": "Гостиная", "devices": living_devices, "room_total": living_total})
        total += living_total
    
    # Кухня
    if room_types.get("has_kitchen"):
        kitchen_devices = [
            device("led_strip"),
            device("water_leak_sensor"),
            device("water_valve"),
            device("smoke_sensor"),
        ]
        kitchen_total = sum(d["price"] * d["quantity"] for d in kitchen_devices)
        rooms_data.append({"room_name": "Кухня", "devices": kitchen_devices, "room_total": kitchen_total})
        total += kitchen_total
    
    # Спальня
    if room_types.get("has_bedroom"):
        bedroom_devices = [
            device("smart_bulb_warm"),
            device("curtain_drive"),
            device("co2_sensor"),
        ]
        bedroom_total = sum(d["price"] * d["quantity"] for d in bedroom_devices)
        rooms_data.append({"room_name": "Спальня", "devices": bedroom_devices, "room_total": bedroom_total})
        total += bedroom_total
    
    # Санузел
    if room_types.get("has_bathroom"):
        bath_devices = [
            device("humidity_sensor_bath"),
            device("uv_sanitizer"),
            device("motion_sensor"),
        ]
        bath_total = sum(d["price"] * d["quantity"] for d in bath_devices)
        rooms_data.append({"room_name": "Санузел", "devices": bath_devices, "room_total": bath_total})
        total += bath_total
    
    # Безопасность (камеры)
    camera_count = 1
    if has_children or has_elderly:
        camera_count = 2
    if _should_include(selected_devices, "security_cameras"):
        camera_count = max(camera_count, 2)
    
    security_devices = [device("camera_indoor", camera_count)]
    security_total = sum(d["price"] * d["quantity"] for d in security_devices)
    rooms_data.append({"room_name": "Система безопасности", "devices": security_devices, "room_total": security_total, "is_service": True})
    total += security_total
    
    # Монтаж
    install_devices = [device("engineer_visit")]
    install_total = INSTALLATION_PRICES["engineer_visit"]["price"]
    rooms_data.append({"room_name": "Монтаж и настройка", "devices": install_devices, "room_total": install_total, "is_service": True})
    total += install_total
    
    # Добавляем выбранные пользователем устройства
    rooms_data = _ensure_user_selected_devices(rooms_data, selected_devices, "comfort")
    total = sum(r["room_total"] for r in rooms_data)
    
    # Сценарии
    comfort_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
        {"name": "Вечерний киносеанс", "description": "Шторы закрыты, свет приглушён, ТВ включён"},
        {"name": "Проветривание", "description": "Автоматическое открытие окон/клапанов при высоком CO2"},
        {"name": "Уход из дома", "description": "Всё выключено, камеры активированы, имитация присутствия"},
    ]
    
    if has_children or _should_include(selected_devices, "security_cameras"):
        comfort_scenarios.append({"name": "Детская безопасность", "description": "Автоматическая блокировка розеток, контроль доступа"})
    
    return {
        "package_name": "comfort",
        "package_title": "Комфорт+",
        "total_price": round(total, 2),
        "rooms_data": rooms_data,
        "scenarios": comfort_scenarios,
    }


# ═══════════════════════════════════════════════════════════════
#  ПАКЕТ №3: Премиум AI-дом
# ═══════════════════════════════════════════════════════════════
def _generate_premium_package(room_types: dict, selected_devices: list, voice_control: bool,
                               has_children: bool, has_elderly: bool, residents: int, budget: str) -> dict:
    rooms_data = []
    total = 0.0
    
    # Входная зона
    entrance_devices = [
        device("motion_sensor"),
        device("smart_bulb"),
        device("door_sensor"),
        device("kinetic_switch"),
    ]
    entrance_total = sum(d["price"] * d["quantity"] for d in entrance_devices)
    rooms_data.append({"room_name": "Входная зона", "devices": entrance_devices, "room_total": entrance_total})
    total += entrance_total
    
    # Гостиная
    if room_types.get("has_living"):
        living_devices = [
            device("smart_socket", 3),
            device("ir_blaster"),
            device("curtain_drive"),
            device("curtain_rail"),
            device("co2_sensor"),
            device("smart_vent"),
            device("temp_sensor"),
        ]
        if voice_control:
            living_devices.append(device("yandex_midi"))  # Премиум колонка
        if _should_include(selected_devices, "lighting"):
            living_devices.append(device("smart_bulb"))
        if _should_include(selected_devices, "climate_control"):
            living_devices.append(device("humidifier"))
        living_total = sum(d["price"] * d["quantity"] for d in living_devices)
        rooms_data.append({"room_name": "Гостиная", "devices": living_devices, "room_total": living_total})
        total += living_total
    
    # Кухня
    if room_types.get("has_kitchen"):
        kitchen_devices = [
            device("led_strip"),
            device("water_leak_sensor"),
            device("water_valve"),
            device("smoke_sensor"),
            device("smart_bulb"),
        ]
        kitchen_total = sum(d["price"] * d["quantity"] for d in kitchen_devices)
        rooms_data.append({"room_name": "Кухня", "devices": kitchen_devices, "room_total": kitchen_total})
        total += kitchen_total
    
    # Спальня
    if room_types.get("has_bedroom"):
        bedroom_devices = [
            device("smart_bulb_warm"),
            device("curtain_drive"),
            device("curtain_rail"),
            device("co2_sensor"),
            device("temp_sensor"),
            device("door_sensor"),
        ]
        bedroom_total = sum(d["price"] * d["quantity"] for d in bedroom_devices)
        rooms_data.append({"room_name": "Спальня", "devices": bedroom_devices, "room_total": bedroom_total})
        total += bedroom_total
    
    # Санузел
    if room_types.get("has_bathroom"):
        bath_devices = [
            device("humidity_sensor_bath"),
            device("uv_sanitizer"),
            device("motion_sensor"),
            device("water_leak_sensor"),
            device("smart_bulb"),
        ]
        bath_total = sum(d["price"] * d["quantity"] for d in bath_devices)
        rooms_data.append({"room_name": "Санузел", "devices": bath_devices, "room_total": bath_total})
        total += bath_total
    
    # Безопасность
    camera_count = 2
    if has_children or has_elderly:
        camera_count = 3
    if _should_include(selected_devices, "security_cameras"):
        camera_count = max(camera_count, 3)
    
    security_devices = [
        device("camera_indoor", camera_count),
        device("camera_outdoor"),
        device("smoke_sensor"),
    ]
    security_total = sum(d["price"] * d["quantity"] for d in security_devices)
    rooms_data.append({"room_name": "Система безопасности", "devices": security_devices, "room_total": security_total, "is_service": True})
    total += security_total
    
    # Беспроводные выключатели
    switch_devices = [
        device("kinetic_switch", 3),
        device("zigbee_hub"),
    ]
    switch_total = sum(d["price"] * d["quantity"] for d in switch_devices)
    rooms_data.append({"room_name": "Беспроводные выключатели", "devices": switch_devices, "room_total": switch_total, "is_service": True})
    total += switch_total
    
    # Энергоменеджмент
    energy_devices = [
        device("smart_meter"),
        device("smart_boiler_switch"),
    ]
    energy_total = sum(d["price"] * d["quantity"] for d in energy_devices)
    rooms_data.append({"room_name": "Энергоменеджмент", "devices": energy_devices, "room_total": energy_total, "is_service": True})
    total += energy_total
    
    # Мультирум-аудио
    if _should_include(selected_devices, "multirum_audio") or room_types.get("has_living"):
        audio_devices = [
            device("multirum_amp"),
            device("speaker_inwall"),
        ]
        audio_total = sum(d["price"] * d["quantity"] for d in audio_devices)
        rooms_data.append({"room_name": "Мультирум-аудио", "devices": audio_devices, "room_total": audio_total, "is_service": True})
        total += audio_total
    
    # Монтаж под ключ
    install_devices = [device("team_visit_2days")]
    install_total = INSTALLATION_PRICES["team_visit_2days"]["price"]
    rooms_data.append({"room_name": "Монтаж под ключ", "devices": install_devices, "room_total": install_total, "is_service": True})
    total += install_total
    
    # Добавляем выбранные пользователем устройства
    rooms_data = _ensure_user_selected_devices(rooms_data, selected_devices, "premium")
    total = sum(r["room_total"] for r in rooms_data)
    
    # Сценарии
    premium_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
        {"name": "Вечерний киносеанс", "description": "Шторы закрыты, свет приглушён, ТВ включён"},
        {"name": "Проветривание", "description": "Автоматическое открытие окон/клапанов при высоком CO2"},
        {"name": "Уход из дома", "description": "Всё выключено, камеры активированы, имитация присутствия"},
        {"name": "Романтический ужин", "description": "Приглушённый свет, музыка, аромадиффузор"},
        {"name": "Энергосбережение", "description": "Автоматическое отключение по ночному тарифу"},
    ]
    
    if has_children:
        premium_scenarios.append({"name": "Детская сказка на ночь", "description": "Проектор, приглушённый свет, аудиосказка"})
    
    return {
        "package_name": "premium",
        "package_title": "Премиум AI-дом",
        "total_price": round(total, 2),
        "rooms_data": rooms_data,
        "scenarios": premium_scenarios,
    }


def _is_auto_select(selected_devices: list) -> bool:
    """Проверяет, нужно ли автоматически подбирать всё (пользователь ничего не выбрал)."""
    return len(selected_devices) == 0


def _should_include(selected_devices: list, category: str) -> bool:
    """
    Определяет, нужно ли включать категорию устройств.
    Если пользователь ничего не выбрал — включаем всё.
    Если выбрал — включаем только то, что выбрал.
    """
    return _is_auto_select(selected_devices) or category in selected_devices


def device(key: str, quantity: int = 1) -> dict:
    """Получить устройство из каталога с количеством."""
    d = DEVICE_CATALOG.get(key)
    if not d:
        return {"key": key, "name": key, "description": "", "price": 0, "quantity": quantity}
    return {
        "key": key,
        "name": d["name"],
        "description": d["description"],
        "price": d["price"],
        "quantity": quantity,
    }


def _default_base_rooms(voice_control: bool) -> list:
    """Если комнаты не распознаны — универсальный набор."""
    rooms = []
    rooms.append({
        "room_name": "Входная зона",
        "devices": [device("motion_sensor"), device("smart_bulb")],
        "room_total": DEVICE_CATALOG["motion_sensor"]["price"] + DEVICE_CATALOG["smart_bulb"]["price"],
    })
    rooms.append({
        "room_name": "Гостиная",
        "devices": [
            device("smart_socket"),
            device("ir_blaster"),
            device("yandex_mini" if voice_control else "smart_socket", 1),
        ],
        "room_total": DEVICE_CATALOG["smart_socket"]["price"]
                       + DEVICE_CATALOG["ir_blaster"]["price"]
                       + (DEVICE_CATALOG["yandex_mini"]["price"] if voice_control else 0),
    })
    rooms.append({
        "room_name": "Кухня",
        "devices": [device("led_strip"), device("water_leak_sensor")],
        "room_total": DEVICE_CATALOG["led_strip"]["price"] + DEVICE_CATALOG["water_leak_sensor"]["price"],
    })
    rooms.append({
        "room_name": "Спальня",
        "devices": [device("smart_bulb_warm")],
        "room_total": DEVICE_CATALOG["smart_bulb_warm"]["price"],
    })
    return rooms