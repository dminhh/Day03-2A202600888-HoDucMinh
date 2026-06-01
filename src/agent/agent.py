import re
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger


class ReActAgent:
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 5):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps

    def get_system_prompt(self) -> str:
        tool_descriptions = "\n".join(
            [f"- {t['name']}: {t['description']}" for t in self.tools]
        )
        return f"""Bạn là trợ lý đặt đồ ăn thông minh. Bạn có các tools sau:
{tool_descriptions}

Hãy dùng format sau:
Thought: suy nghĩ của bạn
Action: tool_name(argument)
Observation: kết quả tool (do hệ thống cung cấp)
... (lặp lại Thought/Action/Observation nếu cần)
Final Answer: câu trả lời cuối cùng cho người dùng

Quy tắc:
- Chỉ dùng tên tool đúng như danh sách trên.
- Argument là chuỗi văn bản đơn giản, không dùng JSON.
- Khi đã có đủ thông tin, viết Final Answer ngay.
- Tên món ăn phải viết đúng chính tả và viết hoa chữ cái đầu, ví dụ: "Phở bò", "Cơm tấm sườn".
- Nếu Observation trả về "Không tìm thấy", hãy thông báo ngay cho người dùng. KHÔNG được tự ý dùng dữ liệu của nhà hàng hoặc món ăn khác thay thế.
- KHÔNG tự tính toán số học. Chỉ dùng đúng các con số từ Observation. Khi cần tổng, cộng chính xác từng số đã có trong Observation."""

    def run(self, user_input: str) -> str:
        """
        TODO (done): Implement the ReAct loop logic.
        1. Generate Thought + Action.
        2. Parse Action and execute Tool.
        3. Append Observation to prompt and repeat until Final Answer.
        """
        logger.log_event("AGENT_START", {"input": user_input, "model": self.llm.model_name})

        conversation = user_input
        steps = 0

        while steps < self.max_steps:
            # Step 1: Generate LLM response
            result = self.llm.generate(conversation, system_prompt=self.get_system_prompt())
            response_text = result["content"]
            logger.log_event("LLM_RESPONSE", {"step": steps, "response": response_text})

            # Step 2: If Final Answer found -> Break loop
            if "Final Answer:" in response_text:
                final = response_text.split("Final Answer:")[-1].strip()
                logger.log_event("AGENT_END", {"steps": steps + 1, "status": "success"})
                return final

            # Step 3: Parse Thought/Action from result
            match = re.search(r'Action:\s*(\w+)\(([^)]*)\)', response_text)
            if match:
                tool_name = match.group(1).strip()
                tool_args = match.group(2).strip().strip("\"'")
                # Step 4: If Action found -> Call tool -> Append Observation
                observation = self._execute_tool(tool_name, tool_args)
                logger.log_event("TOOL_CALL", {"tool": tool_name, "args": tool_args, "observation": observation})
                conversation = f"{conversation}\n{response_text}\nObservation: {observation}"
            else:
                conversation = f"{conversation}\n{response_text}"

            steps += 1

        logger.log_event("AGENT_END", {"steps": steps, "status": "timeout"})
        return "Agent đã vượt quá số bước tối đa mà không có câu trả lời."

    def _execute_tool(self, tool_name: str, args: str) -> str:
        for tool in self.tools:
            if tool["name"] == tool_name:
                try:
                    return tool["fn"](args)
                except Exception as e:
                    return f"Lỗi khi gọi tool {tool_name}: {str(e)}"
        return f"Tool '{tool_name}' không tồn tại. Các tool hợp lệ: {[t['name'] for t in self.tools]}"
