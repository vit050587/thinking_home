"""
Анализатор плана квартиры с помощью ИИ (компьютерное зрение).

В MVP используется имитация распознавания.
В продакшене здесь будет YOLO + OpenCV, обученные на датасетах планировок.
"""
import uuid
import os
from pathlib import Path

from PIL import Image


async def analyze_floor_plan(image_path: str) -> dict:
    """
    Анализирует загруженный план квартиры.

    В реальном проекте:
    - YOLOv8 сегментирует комнаты
    - OpenCV находит окна, двери, розетки
    - Определяется площадь каждой комнаты

    Сейчас возвращаем демо-данные на основе размеров изображения.
    """
    img = Image.open(image_path)
    width, height = img.size

    # Имитация распознавания комнат
    rooms = _detect_rooms_demo(width, height)

    return {
        "rooms": rooms,
        "total_area": round(sum(r["area"] for r in rooms), 1),
        "image_width": width,
        "image_height": height,
    }


def _detect_rooms_demo(width: int, height: int) -> list:
    """
    Демо-распознавание комнат.
    В реальности здесь будет инференс YOLO.
    """
    total = (width * height) / 100000
    return [
        {
            "name": "Прихожая",
            "area": round(total * 0.08, 1),
            "type": "entrance",
            "windows": 0,
            "doors": 1,
        },
        {
            "name": "Гостиная",
            "area": round(total * 0.30, 1),
            "type": "living",
            "windows": 2,
            "doors": 1,
        },
        {
            "name": "Кухня",
            "area": round(total * 0.15, 1),
            "type": "kitchen",
            "windows": 1,
            "doors": 1,
        },
        {
            "name": "Спальня",
            "area": round(total * 0.20, 1),
            "type": "bedroom",
            "windows": 1,
            "doors": 1,
        },
        {
            "name": "Санузел",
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
