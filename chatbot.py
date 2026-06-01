# chatbot.py
import os
from dotenv import load_dotenv
from src.core.openai_provider import OpenAIProvider

load_dotenv()

def run_chatbot():
    llm = OpenAIProvider(
        model_name=os.getenv("DEFAULT_MODEL", "gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY")
    )

    system_prompt = "Bạn là trợ lý đặt đồ ăn. Hãy trả lời câu hỏi của người dùng."

    print("=== CHATBOT BASELINE ===")
    print("(Gõ 'quit' để thoát)\n")

    while True:
        user_input = input("Bạn: ").strip()
        if user_input.lower() == "quit":
            break
        if not user_input:
            continue

        result = llm.generate(user_input, system_prompt=system_prompt)
        print(f"Bot: {result['content']}")
        print(f"[Tokens: {result['usage']['total_tokens']}, Latency: {result['latency_ms']}ms]\n")

if __name__ == "__main__":
    run_chatbot()
