# main.py
import os
from dotenv import load_dotenv
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.tools.get_menu import get_menu
from src.tools.calc_order import calc_order
from src.tools.estimate_delivery import estimate_delivery
from src.tools.calc_total import calc_total

load_dotenv()


def parse_calc_order_args(args: str) -> str:
    """Parse chuỗi args 'restaurant, item, qty' thành lời gọi calc_order."""
    parts = [p.strip() for p in args.split(",")]
    if len(parts) < 3:
        return f"Cần truyền đúng format: calc_order(tên nhà hàng, tên món, số lượng)"
    restaurant = parts[0]
    item = parts[1]
    try:
        qty = int(parts[2])
    except ValueError:
        qty = 1
    return calc_order(restaurant, [item], [qty])


def parse_delivery_args(args: str) -> str:
    """Parse chuỗi args 'restaurant, address' thành lời gọi estimate_delivery."""
    if "," not in args:
        return "Cần cung cấp cả tên nhà hàng và địa chỉ, ví dụ: estimate_delivery(Phở Hà Nội, Quận 1)"
    restaurant, address = args.split(",", 1)
    return estimate_delivery(restaurant.strip(), address.strip())


TOOLS = [
    {
        "name": "get_menu",
        "description": "Lấy menu và giá của nhà hàng. Dùng: get_menu(tên nhà hàng)",
        "fn": lambda args: get_menu(args),
    },
    {
        "name": "calc_order",
        "description": "Tính tổng tiền đơn hàng. Dùng: calc_order(tên nhà hàng, tên món, số lượng)",
        "fn": lambda args: parse_calc_order_args(args),
    },
    {
        "name": "estimate_delivery",
        "description": "Tính phí và thời gian giao hàng. Dùng: estimate_delivery(tên nhà hàng, địa chỉ giao)",
        "fn": lambda args: parse_delivery_args(args),
    },
    {
        "name": "calc_total",
        "description": "Cộng tổng các số tiền. Dùng: calc_total(số1, số2, ...). Ví dụ: calc_total(110000, 15000)",
        "fn": lambda args: calc_total(args),
    },
]


def run_agent():
    llm = OpenAIProvider(
        model_name=os.getenv("DEFAULT_MODEL", "gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY")
    )
    agent = ReActAgent(llm=llm, tools=TOOLS, max_steps=5)

    print("=== REACT AGENT ===")
    print("(Gõ 'quit' để thoát)\n")

    while True:
        user_input = input("Bạn: ").strip()
        if user_input.lower() == "quit":
            break
        if not user_input:
            continue

        answer = agent.run(user_input)
        print(f"Agent: {answer}\n")


if __name__ == "__main__":
    run_agent()
