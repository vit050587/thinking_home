"""
Калькулятор цен с учётом скидок за комплекты.
"""
from app.utils.pricing import DEVICE_CATALOG, INSTALLATION_PRICES


def calculate_discount(devices: list[dict]) -> float:
    """Рассчитать скидку за комплект."""
    total = sum(d["price"] * d["quantity"] for d in devices)
    if total >= 100000:
        return round(total * 0.10, 2)  # 10% скидка
    elif total >= 50000:
        return round(total * 0.05, 2)  # 5% скидка
    return 0.0


def calculate_total_with_discount(devices: list[dict]) -> dict:
    """Посчитать итог со скидкой."""
    subtotal = sum(d["price"] * d["quantity"] for d in devices)
    discount = calculate_discount(devices)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "total": round(subtotal - discount, 2),
    }