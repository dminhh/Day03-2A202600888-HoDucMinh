# src/tools/estimate_delivery.py

RESTAURANT_DISTRICT = {
    "Phở Hà Nội": "Quận 1",
    "Cơm Tấm Sài Gòn": "Quận 3",
    "Bánh Mì Bà Lan": "Quận 5",
}

NEAR_DISTRICTS = {"Quận 1", "Quận 2", "Quận 3", "Quận 4", "Quận 5",
                  "Quận 10", "Quận 11", "Quận 12", "Bình Thạnh", "Tân Bình"}

def estimate_delivery(restaurant_name: str, address: str) -> str:
    """Tính phí và thời gian giao hàng."""
    if restaurant_name not in RESTAURANT_DISTRICT:
        return f"Không tìm thấy nhà hàng '{restaurant_name}'."

    is_near = any(district in address for district in NEAR_DISTRICTS)

    if is_near:
        fee = 15000
        time = "30 phút"
    else:
        fee = 25000
        time = "45 phút"

    return f"Phí giao hàng đến {address}: {fee:,}đ, thời gian ước tính: {time}"
