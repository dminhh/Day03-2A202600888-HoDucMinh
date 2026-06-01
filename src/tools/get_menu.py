# src/tools/get_menu.py

MENU_DATA = {
    "Phở Hà Nội": {
        "Phở bò": 55000,
        "Phở gà": 50000,
        "Nước ngọt": 10000,
    },
    "Cơm Tấm Sài Gòn": {
        "Cơm tấm sườn": 60000,
        "Cơm tấm bì": 55000,
        "Trà đá": 5000,
    },
    "Bánh Mì Bà Lan": {
        "Bánh mì thịt": 25000,
        "Bánh mì trứng": 20000,
        "Cà phê sữa": 20000,
    },
}

def get_menu(restaurant_name: str) -> str:
    """Lấy menu và giá của nhà hàng."""
    data = MENU_DATA.get(restaurant_name)
    if not data:
        return f"Không tìm thấy nhà hàng '{restaurant_name}'. Các nhà hàng hiện có: {', '.join(MENU_DATA.keys())}"
    items = ", ".join([f"{name}: {price:,}đ" for name, price in data.items()])
    return f"Menu {restaurant_name}: {items}"
