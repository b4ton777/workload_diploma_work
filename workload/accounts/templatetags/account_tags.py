from django import template

register = template.Library()


@register.filter
def get_color_for_hours(hours, capacity=8.0):
    """Возвращает цвет для тепловой карты на основе загрузки."""
    try:
        hours = float(hours)
        capacity = float(capacity)
    except (TypeError, ValueError):
        return '#ffffff'

    if hours == 0:
        return '#f0f0f0'
    ratio = hours / capacity
    if ratio <= 0.25:
        return '#b2dfdb'
    elif ratio <= 0.5:
        return '#4db6ac'
    elif ratio <= 0.75:
        return '#00897b'
    elif ratio <= 1.0:
        return '#00695c'
    else:
        return '#d32f2f'  # Перегрузка — красный