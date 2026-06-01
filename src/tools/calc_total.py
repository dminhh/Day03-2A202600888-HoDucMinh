# src/tools/calc_total.py

def calc_total(args: str) -> str:
    """Cộng tổng các số tiền. Dùng: calc_total(số1, số2, ...)"""
    parts = [p.strip().replace(",", "").replace("đ", "").replace(".", "") for p in args.split(",")]
    try:
        numbers = [int(p) for p in parts if p.isdigit() or p.replace(".", "").isdigit()]
        if not numbers:
            return "Không thể tính tổng: cần truyền các số nguyên, ví dụ: calc_total(110000, 15000)"
        total = sum(numbers)
        return f"Tổng cộng: {total:,}đ"
    except Exception as e:
        return f"Lỗi tính tổng: {str(e)}"
