# src/tools/calc_order.py
from src.tools.get_menu import MENU_DATA

def calc_order(restaurant_name: str, items: list, quantities: list) -> str:
    """Tính tổng tiền đơn hàng."""
    menu = MENU_DATA.get(restaurant_name)
    if not menu:
        return f"Không tìm thấy nhà hàng '{restaurant_name}'."

    breakdown = []
    total = 0
    for item, qty in zip(items, quantities):
        price = menu.get(item)
        if price is None:
            return f"Món '{item}' không có trong menu {restaurant_name}."
        subtotal = price * qty
        total += subtotal
        breakdown.append(f"{item} x{qty} = {subtotal:,}đ")

    detail = ", ".join(breakdown)
    return f"Chi tiết: {detail}. Tổng tiền: {total:,}đ"
