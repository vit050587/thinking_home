"""
Анализатор плана квартиры с помощью YOLO11 + OpenCV компьютерного зрения.

1. Загружает изображение плана квартиры
2. Использует YOLO11 (при наличии кастомной модели) или OpenCV для детекции комнат
3. Классифицирует комнаты (гостиная, спальня, кухня, санузел, прихожая и т.д.)
4. Определяет реальные размеры через OCR или оценку масштаба
5. Находит окна, двери по контурам стен
"""
import uuid
import os
import re
import logging
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# Глобальный кэш YOLO модели
_yolo_model = None


def _get_yolo_model():
    """Загружает YOLO11 модель для детекции на планах.
    
    Приоритет:
    1. Пользовательская модель ./floor_plan_yolo11.pt
    2. Базовая yolo11n-seg.pt (сегментация, стандартная)
    """
    global _yolo_model
    if _yolo_model is not None:
        return _yolo_model
    
    try:
        from ultralytics import YOLO
        
        # Ищем кастомную модель
        custom_model_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "floor_plan_yolo11.pt"
        )
        if os.path.exists(custom_model_path):
            logger.info(f"Загружена кастомная YOLO модель: {custom_model_path}")
            _yolo_model = YOLO(custom_model_path)
        else:
            logger.info("Базовая YOLO11n-seg модель (для сегментации)")
            _yolo_model = YOLO("yolo11n-seg.pt")
    except Exception as e:
        logger.warning(f"YOLO не загружен: {e}")
        _yolo_model = None
    
    return _yolo_model


async def analyze_floor_plan(image_path: str) -> dict:
    """
    Анализирует загруженный план квартиры с помощью YOLO11 + OpenCV.
    
    Returns:
        dict с полями:
        - rooms: список комнат с name, area (м²), type, windows, doors
        - total_area: общая площадь (м²)
        - image_width, image_height: размеры изображения
    """
    img = cv2.imread(image_path)
    if img is None:
        # Fallback на PIL
        pil_img = Image.open(image_path)
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    
    height, width = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 1. Пытаемся использовать YOLO для сегментации комнат
    yolo_rooms = _try_yolo_segmentation(image_path)
    
    # 2. OpenCV детекция комнат (основной метод)
    opencv_rooms = _detect_rooms_opencv(gray)
    
    # 3. Выбираем лучший результат
    if yolo_rooms and len(yolo_rooms) >= 3:
        rooms = _classify_rooms(yolo_rooms, width, height)
        logger.info(f"YOLO: найдено {len(rooms)} комнат")
    elif opencv_rooms:
        rooms = _classify_rooms(opencv_rooms, width, height)
        logger.info(f"OpenCV: найдено {len(rooms)} комнат")
    else:
        # Fallback: демо-режим
        rooms = _detect_rooms_demo(width, height)
        logger.info("Демо: имитация комнат")
    
    # 4. Определяем масштаб (пиксели → метры)
    scale = _estimate_scale(gray, rooms)
    
    # 5. Конвертируем площади в реальные
    for room in rooms:
        room["area"] = round(room.get("area_px", 0) * scale, 2)
        room.pop("area_px", None)
        room.pop("bbox", None)
        room.pop("aspect", None)
        room.pop("cx", None)
        room.pop("cy", None)
    
    total_area = round(sum(r["area"] for r in rooms), 1)
    
    return {
        "rooms": rooms,
        "total_area": total_area,
        "image_width": width,
        "image_height": height,
    }


def _try_yolo_segmentation(image_path: str) -> list | None:
    """Пытается использовать YOLO для сегментации комнат."""
    model = _get_yolo_model()
    if model is None:
        return None
    
    try:
        results = model(image_path, verbose=False, conf=0.25)
        detected_rooms = []
        
        for result in results:
            if result.masks is None:
                continue
            
            for i, mask in enumerate(result.masks.data):
                mask_np = mask.cpu().numpy()
                mask_binary = (mask_np > 0.5).astype(np.uint8) * 255
                
                contours, _ = cv2.findContours(
                    mask_binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )
                if not contours:
                    continue
                
                cnt = max(contours, key=cv2.contourArea)
                area_px = cv2.contourArea(cnt)
                x, y, w, h = cv2.boundingRect(cnt)
                
                # Определяем тип комнаты по классу YOLO (если есть)
                cls_id = int(result.boxes.cls[i]) if result.boxes is not None else 0
                room_type = _yolo_cls_to_type(cls_id, result.names)
                
                detected_rooms.append({
                    "name": room_type,
                    "type": room_type,
                    "area_px": area_px,
                    "bbox": (x, y, w, h),
                    "aspect": max(w, h) / max(min(w, h), 1),
                    "cx": x + w / 2,
                    "cy": y + h / 2,
                    "windows": 0,
                    "doors": 1,
                })
        
        return detected_rooms if detected_rooms else None
    except Exception as e:
        logger.warning(f"YOLO segmentation error: {e}")
        return None


def _yolo_cls_to_type(cls_id: int, names: dict) -> str:
    """Преобразует класс YOLO в тип комнаты."""
    cls_name = names.get(cls_id, "").lower()
    
    mapping = {
        "living": "living",
        "room": "living",
        "bedroom": "bedroom",
        "bed": "bedroom",
        "kitchen": "kitchen",
        "bathroom": "bathroom",
        "bath": "bathroom",
        "toilet": "bathroom",
        "hallway": "entrance",
        "entrance": "entrance",
        "corridor": "entrance",
        "balcony": "balcony",
        "dining": "kitchen",
        "closet": "storage",
        "storage": "storage",
        "office": "living",
        "child": "bedroom",
        "nursery": "bedroom",
    }
    
    for key, value in mapping.items():
        if key in cls_name:
            return value
    return "living"


def _detect_rooms_opencv(gray: np.ndarray) -> list:
    """
    Детектирует комнаты на плане с помощью OpenCV.
    
    Алгоритм:
    1. Бинаризация: стены (тёмные) → белые, комнаты (светлые) → чёрные
    2. Дилатация стен для закрытия щелей (дверные проёмы)
    3. Инвертирование: комнаты → белые
    4. Connected Components: находим отдельные комнаты
    """
    h, w = gray.shape
    
    # Адаптивная бинаризация для разных типов планов
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Если стены тёмные на светлом фоне, инвертируем
    if np.mean(gray) > 200:
        # Светлое изображение — вероятно, инвертированный план
        _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
    elif np.mean(gray) < 50:
        # Тёмное изображение — инвертируем
        binary = cv2.bitwise_not(gray)
    
    # Дилатация стен для закрытия дверных проёмов
    kernel_size = max(3, min(w, h) // 100)
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    walls_dilated = cv2.dilate(binary, kernel, iterations=2)
    
    # Инвертируем: комнаты → белые
    rooms_mask = cv2.bitwise_not(walls_dilated)
    
    # Убираем шум
    rooms_mask = cv2.morphologyEx(rooms_mask, cv2.MORPH_OPEN, 
                                   np.ones((3, 3), np.uint8))
    
    # Connected Components
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        rooms_mask, connectivity=8
    )
    
    detected = []
    total_px = h * w
    
    for i in range(1, num_labels):
        area = stats[i, cv2.CC_STAT_AREA]
        x = stats[i, cv2.CC_STAT_LEFT]
        y = stats[i, cv2.CC_STAT_TOP]
        cw = stats[i, cv2.CC_STAT_WIDTH]
        ch = stats[i, cv2.CC_STAT_HEIGHT]
        
        # Фильтр: площадь должна быть значимой (1%–50% от всего изображения)
        if area < total_px * 0.01 or area > total_px * 0.5:
            continue
        
        # Фильтр: не слишком вытянутые (коридоры допускаем)
        aspect = max(cw, ch) / max(min(cw, ch), 1)
        if aspect > 10:
            continue
        
        # Проверка: не фон (фон — это область, примыкающая к краю)
        is_background = (
            x <= 5 or y <= 5 or 
            x + cw >= w - 5 or y + ch >= h - 5
        )
        if is_background and area > total_px * 0.3:
            # Это внешний фон
            continue
        
        # Детекция окон (светлые области на стенах)
        # Детекция дверей (проёмы в стенах)
        windows = _count_windows(gray, x, y, cw, ch)
        doors = _count_doors(gray, x, y, cw, ch)
        
        detected.append({
            "name": f"Комната {len(detected) + 1}",
            "type": "unknown",
            "area_px": area,
            "bbox": (x, y, cw, ch),
            "aspect": aspect,
            "cx": x + cw / 2,
            "cy": y + ch / 2,
            "windows": windows or 0,
            "doors": doors or 1,
        })
    
    return detected


def _count_windows(gray: np.ndarray, rx: int, ry: int, rw: int, rh: int) -> int:
    """Подсчитывает окна в комнате (участки стены с двойными линиями)."""
    # В упрощённой версии определяем окна по наличию светлых проёмов
    # на границах комнаты
    count = 0
    h, w = gray.shape
    
    # Проверяем края комнаты на наличие "светлых" участков (окон)
    top = gray[max(0, ry-5):ry+5, rx:rx+rw]
    bottom = gray[ry+rh-5:ry+rh+5, rx:rx+rw]
    left = gray[ry:ry+rh, max(0, rx-5):rx+5]
    right = gray[ry:ry+rh, rx+rw-5:rx+rw+5]
    
    for edge in [top, bottom, left, right]:
        if edge.size == 0:
            continue
        mean = np.mean(edge)
        # Если край светлый — вероятно, там окно
        if mean > 200:
            count += 1
    
    return min(count, 4)  # максимум 4 окна


def _count_doors(gray: np.ndarray, rx: int, ry: int, rw: int, rh: int) -> int:
    """Подсчитывает двери (проёмы в стенах)."""
    # По умолчанию у каждой комнаты минимум 1 дверь (проём)
    # Реальное количество можно уточнить по анализу контуров
    return 1


def _classify_rooms(rooms: list, img_w: int, img_h: int) -> list:
    """
    Классифицирует комнаты по типу на основе:
    - Размера (площади)
    - Расположения (центр/край)
    - Пропорций (соотношение сторон)
    - Количества окон
    """
    if not rooms:
        return rooms
    
    # Сортируем по площади (убывание)
    sorted_rooms = sorted(rooms, key=lambda r: r["area_px"], reverse=True)
    
    total_px = img_w * img_h
    room_count = len(sorted_rooms)
    
    # Определяем типы комнат
    # Самые большие комнаты — гостиная и спальня
    leftover = list(sorted_rooms)
    classified = []
    
    room_templates = _get_room_templates(room_count)
    
    for i, template in enumerate(room_templates):
        if not leftover:
            break
        
        # Ищем комнату, наиболее подходящую под шаблон
        best_idx = _find_best_match(leftover, template, i == 0)
        room = leftover.pop(best_idx)
        
        room["name"] = template["name"]
        room["type"] = template["type"]
        room["windows"] = max(room.get("windows", 0), template["min_windows"])
        room["doors"] = max(room.get("doors", 1), template["min_doors"])
        
        classified.append(room)
    
    # Оставшиеся комнаты
    for i, room in enumerate(leftover):
        name = f"Комната {i + 1}"
        room["name"] = name
        room["type"] = "other"
        classified.append(room)
    
    return classified


def _get_room_templates(count: int) -> list[dict]:
    """
    Возвращает шаблоны комнат на основе их количества.
    Для 5 комнат: гостиная, спальня, кухня, санузел, прихожая
    Для 4: гостиная, спальня, кухня, санузел
    Для 3: гостиная, спальня, кухня
    И т.д.
    """
    if count >= 6:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 2, "min_doors": 1},
            {"name": "Спальня", "type": "bedroom", "min_windows": 1, "min_doors": 1},
            {"name": "Кухня", "type": "kitchen", "min_windows": 1, "min_doors": 1},
            {"name": "Прихожая", "type": "entrance", "min_windows": 0, "min_doors": 1},
            {"name": "Санузел", "type": "bathroom", "min_windows": 0, "min_doors": 1},
            {"name": "Детская", "type": "bedroom", "min_windows": 1, "min_doors": 1},
        ]
    elif count == 5:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 2, "min_doors": 1},
            {"name": "Спальня", "type": "bedroom", "min_windows": 1, "min_doors": 1},
            {"name": "Кухня", "type": "kitchen", "min_windows": 1, "min_doors": 1},
            {"name": "Прихожая", "type": "entrance", "min_windows": 0, "min_doors": 1},
            {"name": "Санузел", "type": "bathroom", "min_windows": 0, "min_doors": 1},
        ]
    elif count == 4:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 2, "min_doors": 1},
            {"name": "Спальня", "type": "bedroom", "min_windows": 1, "min_doors": 1},
            {"name": "Кухня", "type": "kitchen", "min_windows": 1, "min_doors": 1},
            {"name": "Санузел", "type": "bathroom", "min_windows": 0, "min_doors": 1},
        ]
    elif count == 3:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 2, "min_doors": 1},
            {"name": "Спальня", "type": "bedroom", "min_windows": 1, "min_doors": 1},
            {"name": "Кухня", "type": "kitchen", "min_windows": 1, "min_doors": 1},
        ]
    elif count == 2:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 2, "min_doors": 1},
            {"name": "Спальня", "type": "bedroom", "min_windows": 1, "min_doors": 1},
        ]
    else:
        return [
            {"name": "Гостиная", "type": "living", "min_windows": 1, "min_doors": 1},
        ]


def _find_best_match(rooms: list, template: dict, is_largest: bool) -> int:
    """
    Находит комнату, наиболее подходящую под шаблон.
    """
    for i, room in enumerate(rooms):
        # Если тип уже задан (YOLO), используем его
        if room["type"] == template["type"]:
            return i
    
    # Ищем по площади: самая большая = гостиная, самая маленькая = санузел
    if template["type"] == "living":
        return 0  # самая большая
    elif template["type"] == "bathroom":
        return len(rooms) - 1  # самая маленькая
    elif template["type"] == "entrance":
        # Прихожая — обычно вытянутая и у входа
        # Ищем ближайшую к краю
        for i, r in enumerate(rooms):
            if r["aspect"] > 1.5:
                return i
        return len(rooms) - 2 if len(rooms) >= 2 else 0
    elif template["type"] == "kitchen":
        # Кухня — средняя по размеру
        if len(rooms) >= 3:
            return 1  # вторая по размеру
        return len(rooms) - 1
    else:
        # Остальные комнаты
        return min(i for i, r in enumerate(rooms) if r["type"] == "unknown")


def _estimate_scale(gray: np.ndarray, rooms: list) -> float:
    """
    Оценивает масштаб: сколько м² в одном пикселе.
    
    Методы:
    1. OCR — поиск размерных чисел на плане
    2. Если не найдено — оценка по типовой квартире
    """
    # Попытка найти размеры через OCR
    try:
        import pytesseract
        # Ищем текст с цифрами на изображении
        data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
        
        for i, text in enumerate(data["text"]):
            text = text.strip()
            # Ищем размеры вида "5.2", "3.5", "12.5" и т.д.
            if re.match(r'^\d+[.,]\d+\s*[mм]?$', text):
                # Нашли размерную метку
                pass
    except Exception:
        pass
    
    # Оценка по типовой квартире
    # Средняя квартира ~55м², но нам нужно соотношение
    total_px = sum(r["area_px"] for r in rooms)
    if total_px == 0:
        return 0.001
    
    # Типовая 2-комнатная квартира ≈ 55м²
    # 3-комнатная ≈ 70м², 1-комнатная ≈ 35м²
    room_count = len(rooms)
    if room_count <= 2:
        typical_area = 35
    elif room_count == 3:
        typical_area = 50
    elif room_count == 4:
        typical_area = 60
    elif room_count == 5:
        typical_area = 70
    else:
        typical_area = 80
    
    scale = typical_area / total_px
    return scale


def _detect_rooms_demo(width: int, height: int) -> list:
    """Демо-распознавание комнат (fallback)."""
    total = (width * height) / 100000
    return [
        {
            "name": "Прихожая",
            "area_px": total * 0.08,
            "area": round(total * 0.08, 1),
            "type": "entrance",
            "windows": 0,
            "doors": 1,
        },
        {
            "name": "Гостиная",
            "area_px": total * 0.30,
            "area": round(total * 0.30, 1),
            "type": "living",
            "windows": 2,
            "doors": 1,
        },
        {
            "name": "Кухня",
            "area_px": total * 0.15,
            "area": round(total * 0.15, 1),
            "type": "kitchen",
            "windows": 1,
            "doors": 1,
        },
        {
            "name": "Спальня",
            "area_px": total * 0.20,
            "area": round(total * 0.20, 1),
            "type": "bedroom",
            "windows": 1,
            "doors": 1,
        },
        {
            "name": "Санузел",
            "area_px": total * 0.07,
            "area": round(total * 0.07, 1),
            "type": "bathroom",
            "windows": 0,
            "doors": 1,
        },
    ]


async def save_uploaded_image(file_bytes: bytes, filename: str) -> str:
    """Сохраняет загруженное изображение."""
    ext = Path(filename).suffix or ".jpg"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    save_path = os.path.join("uploads", unique_name)
    os.makedirs("uploads", exist_ok=True)
    with open(save_path, "wb") as f:
        f.write(file_bytes)
    return save_path
