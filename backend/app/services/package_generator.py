"""
Генератор трёх пакетов умного дома на основе плана и ответов пользователя.
"""
from app.utils.pricing import DEVICE_CATALOG, INSTALLATION_PRICES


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
    - rooms: список комнат с их характеристиками
    - answers: ответы на вопросы пользователя
    
    Возвращает список пакетов с комнатами, устройствами и сценариями.
    """
    # Определяем, какие комнаты есть
    room_names = [r.get("name", "").lower() for r in rooms]
    has_living = any("гости" in r or "living" in r or "hall" in r or "зал" in r for r in room_names)
    has_bedroom = any("спаль" in r or "bed" in r for r in room_names)
    has_kitchen = any("кух" in r or "kitchen" in r for r in room_names)
    has_bathroom = any("сануз" in r or "bath" in r or "ван" in r or "туал" in r or "wc" in r for r in room_names)
    has_entrance = any("вход" in r or "entrance" in r or "коридор" in r or "hallway" in r or "прихож" in r for r in room_names)
    has_children_room = any("детск" in r or "child" in r or "nursery" in r for r in room_names)
    has_balcony = any("балкон" in r or "balcony" in r for r in room_names)

    residents = answers.get("residents", 1)
    has_children = answers.get("has_children", False)
    has_elderly = answers.get("has_elderly", False)
    voice_control = answers.get("voice_control", True)
    budget = answers.get("budget_level", "economy")

    # ─── ПАКЕТ №1: Базовый Уют ─────────────────────────────
    base_rooms = []
    base_total = 0.0

    # Входная зона
    entrance_devices = []
    entrance_devices.append(device("motion_sensor"))
    entrance_devices.append(device("smart_bulb"))
    entrance_total = sum(d["price"] * d["quantity"] for d in entrance_devices)
    base_rooms.append({
        "room_name": "Входная зона",
        "devices": entrance_devices,
        "room_total": entrance_total,
    })
    base_total += entrance_total

    # Гостиная
    if has_living:
        living_devices = []
        living_devices.append(device("smart_socket"))
        living_devices.append(device("ir_blaster"))
        if voice_control:
            living_devices.append(device("yandex_mini"))
        living_total = sum(d["price"] * d["quantity"] for d in living_devices)
        base_rooms.append({
            "room_name": "Гостиная",
            "devices": living_devices,
            "room_total": living_total,
        })
        base_total += living_total

    # Кухня
    if has_kitchen:
        kitchen_devices = []
        kitchen_devices.append(device("led_strip"))
        kitchen_devices.append(device("water_leak_sensor"))
        kitchen_total = sum(d["price"] * d["quantity"] for d in kitchen_devices)
        base_rooms.append({
            "room_name": "Кухня",
            "devices": kitchen_devices,
            "room_total": kitchen_total,
        })
        base_total += kitchen_total

    # Спальня
    if has_bedroom:
        bedroom_devices = []
        bedroom_devices.append(device("smart_bulb_warm"))
        bedroom_total = sum(d["price"] * d["quantity"] for d in bedroom_devices)
        base_rooms.append({
            "room_name": "Спальня",
            "devices": bedroom_devices,
            "room_total": bedroom_total,
        })
        base_total += bedroom_total

    # Если не определили комнаты — добавим универсальные
    if not base_rooms:
        base_rooms = _default_base_rooms(voice_control)
        base_total = sum(r["room_total"] for r in base_rooms)

    # Сценарии
    base_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
    ]

    base_package = {
        "package_name": "base",
        "package_title": "Базовый Уют",
        "total_price": round(base_total, 2),
        "rooms_data": base_rooms,
        "scenarios": base_scenarios,
    }

    # ─── ПАКЕТ №2: Комфорт+ ────────────────────────────────
    comfort_rooms = [dict(r) for r in base_rooms]  # копируем базу
    comfort_total = base_total

    # Добавляем шторы в гостиную и спальню
    for room in comfort_rooms:
        rn = room["room_name"].lower()
        if "гости" in rn or "зал" in rn or "living" in rn:
            room["devices"].append(device("curtain_drive"))
            room["room_total"] += DEVICE_CATALOG["curtain_drive"]["price"]
            comfort_total += DEVICE_CATALOG["curtain_drive"]["price"]
        if "спаль" in rn or "bed" in rn:
            room["devices"].append(device("curtain_drive"))
            room["room_total"] += DEVICE_CATALOG["curtain_drive"]["price"]
            comfort_total += DEVICE_CATALOG["curtain_drive"]["price"]

    # Камеры
    camera_devices = []
    camera_devices.append(device("camera_indoor"))
    if has_children or has_elderly:
        camera_devices.append(device("camera_indoor"))  # дополнительная камера
    camera_total = sum(d["price"] * d["quantity"] for d in camera_devices)
    comfort_rooms.append({
        "room_name": "Система безопасности",
        "devices": camera_devices,
        "room_total": camera_total,
    })
    comfort_total += camera_total

    # CO2-датчики в спальню и гостиную
    for room in comfort_rooms:
        rn = room["room_name"].lower()
        if "гости" in rn or "спаль" in rn:
            room["devices"].append(device("co2_sensor"))
            room["room_total"] += DEVICE_CATALOG["co2_sensor"]["price"]
            comfort_total += DEVICE_CATALOG["co2_sensor"]["price"]

    # Умный санузел
    if has_bathroom:
        bath_devices = []
        bath_devices.append(device("humidity_sensor_bath"))
        bath_devices.append(device("uv_sanitizer"))
        bath_total = sum(d["price"] * d["quantity"] for d in bath_devices)
        comfort_rooms.append({
            "room_name": "Санузел",
            "devices": bath_devices,
            "room_total": bath_total,
        })
        comfort_total += bath_total

    # Адаптивный свет (замена лампочек на более дорогие)
    # В базовом пакете уже есть smart_bulb_warm — это и есть адаптивный свет

    # Монтаж
    comfort_rooms.append({
        "room_name": "Монтаж и настройка",
        "devices": [device("engineer_visit")],
        "room_total": INSTALLATION_PRICES["engineer_visit"]["price"],
    })
    comfort_total += INSTALLATION_PRICES["engineer_visit"]["price"]

    comfort_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
        {"name": "Вечерний киносеанс", "description": "Шторы закрыты, свет приглушён, ТВ включён"},
        {"name": "Проветривание", "description": "Автоматическое открытие окон/клапанов при высоком CO2"},
        {"name": "Уход из дома", "description": "Всё выключено, камеры активированы, имитация присутствия"},
    ]

    comfort_package = {
        "package_name": "comfort",
        "package_title": "Комфорт+",
        "total_price": round(comfort_total, 2),
        "rooms_data": comfort_rooms,
        "scenarios": comfort_scenarios,
    }

    # ─── ПАКЕТ №3: Премиум AI-дом ──────────────────────────
    premium_rooms = [dict(r) for r in comfort_rooms]
    premium_total = comfort_total

    # Кинетические выключатели
    premium_rooms.append({
        "room_name": "Беспроводные выключатели",
        "devices": [
            device("kinetic_switch", 3),
            device("zigbee_hub"),
        ],
        "room_total": DEVICE_CATALOG["kinetic_switch"]["price"] * 3 + DEVICE_CATALOG["zigbee_hub"]["price"],
    })
    premium_total += DEVICE_CATALOG["kinetic_switch"]["price"] * 3 + DEVICE_CATALOG["zigbee_hub"]["price"]

    # Энергоменеджмент
    premium_rooms.append({
        "room_name": "Энергоменеджмент",
        "devices": [
            device("smart_meter"),
            device("smart_boiler_switch"),
        ],
        "room_total": DEVICE_CATALOG["smart_meter"]["price"] + DEVICE_CATALOG["smart_boiler_switch"]["price"],
    })
    premium_total += DEVICE_CATALOG["smart_meter"]["price"] + DEVICE_CATALOG["smart_boiler_switch"]["price"]

    # Мультирум-аудио
    premium_rooms.append({
        "room_name": "Мультирум-аудио",
        "devices": [
            device("multirum_amp"),
            device("speaker_inwall"),
        ],
        "room_total": DEVICE_CATALOG["multirum_amp"]["price"] + DEVICE_CATALOG["speaker_inwall"]["price"],
    })
    premium_total += DEVICE_CATALOG["multirum_amp"]["price"] + DEVICE_CATALOG["speaker_inwall"]["price"]

    # Замена колонки на премиум
    for room in premium_rooms:
        rn = room["room_name"].lower()
        if "гости" in rn or "living" in rn or "зал" in rn:
            # Заменяем Яндекс Мини на Миди
            for i, d in enumerate(room["devices"]):
                if d["key"] == "yandex_mini":
                    room["devices"][i] = device("yandex_midi")
                    diff = DEVICE_CATALOG["yandex_midi"]["price"] - DEVICE_CATALOG["yandex_mini"]["price"]
                    room["room_total"] += diff
                    premium_total += diff
                    break

    # Замена монтажа на бригаду
    for room in premium_rooms:
        rn = room["room_name"].lower()
        if "монтаж" in rn:
            room["devices"] = [device("team_visit_2days")]
            diff = INSTALLATION_PRICES["team_visit_2days"]["price"] - INSTALLATION_PRICES["engineer_visit"]["price"]
            room["room_total"] = INSTALLATION_PRICES["team_visit_2days"]["price"]
            premium_total += diff
            break

    premium_scenarios = [
        {"name": "Доброе утро", "description": "Плавное включение света, музыка, подъём штор"},
        {"name": "Спокойной ночи", "description": "Выключение всего света и электроприборов"},
        {"name": "Вечерний киносеанс", "description": "Шторы закрыты, свет приглушён, ТВ включён"},
        {"name": "Проветривание", "description": "Автоматическое открытие окон/клапанов при высоком CO2"},
        {"name": "Уход из дома", "description": "Всё выключено, камеры активированы, имитация присутствия"},
        {"name": "Романтический ужин", "description": "Приглушённый свет, музыка, аромадиффузор"},
        {"name": "Детская сказка на ночь", "description": "Проектор, приглушённый свет, аудиосказка"},
    ]

    premium_package = {
        "package_name": "premium",
        "package_title": "Премиум AI-дом",
        "total_price": round(premium_total, 2),
        "rooms_data": premium_rooms,
        "scenarios": premium_scenarios,
    }

    return [base_package, comfort_package, premium_package]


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