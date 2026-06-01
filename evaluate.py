# evaluate.py
# Phase 5: So sánh Chatbot vs ReAct Agent trên cùng test cases
import os
import time
import json
from dotenv import load_dotenv
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.tools.get_menu import get_menu
from src.tools.calc_order import calc_order
from src.tools.estimate_delivery import estimate_delivery
from src.tools.calc_total import calc_total

load_dotenv()

# ── Test cases ──────────────────────────────────────────────────────────────
TEST_CASES = [
    {
        "id": 1,
        "type": "simple",
        "input": "Menu Phở Hà Nội gồm những món gì?",
        "expected_keywords": ["Phở bò", "55,000"],
    },
    {
        "id": 2,
        "type": "multi-step",
        "input": "2 tô phở bò tại Phở Hà Nội ship về Quận 1 hết bao nhiêu?",
        "expected_keywords": ["125,000"],
    },
    {
        "id": 3,
        "type": "multi-step",
        "input": "1 phần cơm tấm sườn tại Cơm Tấm Sài Gòn ship về Bình Dương hết bao nhiêu?",
        "expected_keywords": ["85,000"],
    },
    {
        "id": 4,
        "type": "error-handling",
        "input": "2 tô phở bò tại Phở Sài Gòn hết bao nhiêu?",
        "expected_keywords": ["không tìm thấy"],
    },
    {
        "id": 5,
        "type": "simple",
        "input": "Bánh Mì Bà Lan có những món gì?",
        "expected_keywords": ["Bánh mì thịt", "25,000"],
    },
]

# ── Tools setup ──────────────────────────────────────────────────────────────
def parse_calc_order_args(args: str) -> str:
    parts = [p.strip() for p in args.split(",")]
    if len(parts) < 3:
        return "Cần truyền đúng format: calc_order(tên nhà hàng, tên món, số lượng)"
    restaurant, item = parts[0], parts[1]
    try:
        qty = int(parts[2])
    except ValueError:
        qty = 1
    return calc_order(restaurant, [item], [qty])

def parse_delivery_args(args: str) -> str:
    if "," not in args:
        return "Cần cung cấp cả tên nhà hàng và địa chỉ"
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

# ── Helpers ──────────────────────────────────────────────────────────────────
def check_answer(answer: str, keywords: list) -> bool:
    answer_lower = answer.lower()
    return all(kw.lower() in answer_lower for kw in keywords)

def run_chatbot(llm, user_input: str) -> dict:
    system_prompt = "Bạn là trợ lý đặt đồ ăn. Hãy trả lời câu hỏi của người dùng."
    start = time.time()
    result = llm.generate(user_input, system_prompt=system_prompt)
    latency = int((time.time() - start) * 1000)
    return {
        "answer": result["content"],
        "tokens": result["usage"]["total_tokens"],
        "latency_ms": result["latency_ms"],
    }

def run_agent(agent, user_input: str) -> dict:
    start = time.time()
    answer = agent.run(user_input)
    latency = int((time.time() - start) * 1000)
    return {
        "answer": answer,
        "latency_ms": latency,
    }

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    llm = OpenAIProvider(
        model_name=os.getenv("DEFAULT_MODEL", "gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY")
    )
    agent = ReActAgent(llm=llm, tools=TOOLS, max_steps=5)

    chatbot_results = []
    agent_results = []

    print("=" * 70)
    print("PHASE 5: EVALUATION — Chatbot vs ReAct Agent")
    print("=" * 70)

    for tc in TEST_CASES:
        print(f"\n[Case {tc['id']}] [{tc['type'].upper()}] {tc['input']}")
        print("-" * 70)

        # Chatbot
        cb = run_chatbot(llm, tc["input"])
        cb_correct = check_answer(cb["answer"], tc["expected_keywords"])
        chatbot_results.append({**tc, **cb, "correct": cb_correct})
        print(f"  CHATBOT  | {'✅' if cb_correct else '❌'} | {cb['latency_ms']}ms | {cb['tokens']} tokens")
        print(f"           | {cb['answer'][:100]}...")

        # Agent
        ag = run_agent(agent, tc["input"])
        ag_correct = check_answer(ag["answer"], tc["expected_keywords"])
        agent_results.append({**tc, **ag, "correct": ag_correct})
        print(f"  AGENT    | {'✅' if ag_correct else '❌'} | {ag['latency_ms']}ms")
        print(f"           | {ag['answer'][:100]}...")

    # ── Summary table ────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("SUMMARY TABLE")
    print("=" * 70)
    header = f"{'Case':<6} {'Type':<15} {'Chatbot':<10} {'Agent':<10} {'Winner':<10}"
    print(header)
    print("-" * 70)

    chatbot_wins = agent_wins = draws = 0
    for cb, ag in zip(chatbot_results, agent_results):
        if cb["correct"] and ag["correct"]:
            winner = "Draw"
            draws += 1
        elif ag["correct"]:
            winner = "Agent ✅"
            agent_wins += 1
        elif cb["correct"]:
            winner = "Chatbot ✅"
            chatbot_wins += 1
        else:
            winner = "Both ❌"

        cb_label = "✅ Correct" if cb["correct"] else "❌ Wrong"
        ag_label = "✅ Correct" if ag["correct"] else "❌ Wrong"
        print(f"{cb['id']:<6} {cb['type']:<15} {cb_label:<10} {ag_label:<10} {winner}")

    print("-" * 70)
    cb_total = sum(1 for r in chatbot_results if r["correct"])
    ag_total = sum(1 for r in agent_results if r["correct"])
    cb_avg_lat = sum(r["latency_ms"] for r in chatbot_results) // len(chatbot_results)
    ag_avg_lat = sum(r["latency_ms"] for r in agent_results) // len(agent_results)
    cb_avg_tok = sum(r["tokens"] for r in chatbot_results) // len(chatbot_results)

    print(f"\nSuccess Rate : Chatbot {cb_total}/{len(TEST_CASES)} | Agent {ag_total}/{len(TEST_CASES)}")
    print(f"Avg Latency  : Chatbot {cb_avg_lat}ms | Agent {ag_avg_lat}ms")
    print(f"Avg Tokens   : Chatbot {cb_avg_tok} | Agent N/A (multi-call)")
    print(f"Wins         : Agent {agent_wins} | Chatbot {chatbot_wins} | Draw {draws}")

    # ── Export markdown ──────────────────────────────────────────────────────
    md_lines = [
        "## Experiment 2: Chatbot vs Agent — Full Evaluation\n",
        f"| Case | Type | Input | Chatbot | Agent | Winner |",
        f"|:-----|:-----|:------|:--------|:------|:-------|",
    ]
    for cb, ag in zip(chatbot_results, agent_results):
        cb_label = "✅" if cb["correct"] else "❌"
        ag_label = "✅" if ag["correct"] else "❌"
        if cb["correct"] and ag["correct"]:
            winner = "Draw"
        elif ag["correct"]:
            winner = "**Agent**"
        elif cb["correct"]:
            winner = "**Chatbot**"
        else:
            winner = "Both ❌"
        md_lines.append(f"| {cb['id']} | {cb['type']} | {cb['input'][:50]}... | {cb_label} | {ag_label} | {winner} |")

    md_lines += [
        "",
        f"**Success Rate:** Chatbot {cb_total}/{len(TEST_CASES)} ({cb_total*100//len(TEST_CASES)}%) | Agent {ag_total}/{len(TEST_CASES)} ({ag_total*100//len(TEST_CASES)}%)",
        f"**Avg Latency:** Chatbot {cb_avg_lat}ms | Agent {ag_avg_lat}ms",
        f"**Avg Tokens:** Chatbot {cb_avg_tok} tokens/call",
    ]

    out_path = "report/evaluation_results.md"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"\n✅ Markdown exported to: {out_path}")
    print("   Paste vào Group Report Section 5.\n")

if __name__ == "__main__":
    main()
