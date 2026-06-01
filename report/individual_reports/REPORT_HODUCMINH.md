# Individual Report: Lab 3 - Chatbot vs ReAct Agent

- **Student Name**: Ho Duc Minh
- **Student ID**: 2A202600888
- **Date**: 2026-06-01

---

## I. Technical Contribution (15 Points)

### Modules Implemented

| File | Mô tả |
|------|-------|
| `src/tools/get_menu.py` | Tool tra menu 3 nhà hàng Việt với mock data |
| `src/tools/calc_order.py` | Tool tính tổng tiền theo món và số lượng |
| `src/tools/estimate_delivery.py` | Tool tính phí ship theo quận |
| `src/tools/calc_total.py` | Tool cộng tổng số tiền (thêm ở v3) |
| `src/agent/agent.py` | Implement vòng lặp ReAct + system prompt v1→v2→v3 |
| `chatbot.py` | Baseline chatbot không có tools |
| `main.py` | Entry point wire agent với 4 tools |
| `evaluate.py` | Script đánh giá tự động Chatbot vs Agent |
| `tests/test_tools.py` | 13 unit tests cho tools và agent |

### Code Highlights

**ReAct loop trong `src/agent/agent.py:44-68`:**
```python
while steps < self.max_steps:
    result = self.llm.generate(conversation, system_prompt=self.get_system_prompt())
    response_text = result["content"]

    if "Final Answer:" in response_text:
        final = response_text.split("Final Answer:")[-1].strip()
        return final

    match = re.search(r'Action:\s*(\w+)\(([^)]*)\)', response_text)
    if match:
        tool_name = match.group(1).strip()
        tool_args = match.group(2).strip().strip("\"'")
        observation = self._execute_tool(tool_name, tool_args)
        conversation = f"{conversation}\n{response_text}\nObservation: {observation}"

    steps += 1
```

**Tool dispatch trong `_execute_tool()` (`src/agent/agent.py:73-80`):** Duyệt danh sách tools theo tên, gọi `fn(args)`, wrap exception thành string để agent có thể xử lý tiếp.

### Documentation

- `get_menu` → trả về string "Menu X: Món A: giá, Món B: giá" → LLM đọc trực tiếp trong Observation
- `calc_order` → nhận `(restaurant, items, quantities)`, tính tổng → trả về breakdown + tổng
- `estimate_delivery` → so sánh địa chỉ với NEAR_DISTRICTS set → phân loại phí 15k/25k
- `calc_total` → nhận chuỗi "số1, số2, ..." → cộng tổng bằng code, không để LLM tự tính
- Agent nhận Observation từ tool, append vào `conversation`, tiếp tục vòng lặp đến khi gặp `Final Answer:`

---

## II. Debugging Case Study (10 Points)

### Problem Description

Agent v1 gặp 2 lỗi khi test:

**Lỗi 1 — Case-sensitive mismatch (tự recover):**
Agent gọi `calc_order(Phở Hà Nội, phở bò, 2)` với tên món viết thường, nhưng MENU_DATA lưu "Phở bò" (viết hoa).

**Lỗi 2 — Hallucination khi nhà hàng không tồn tại (không recover):**
Khi user hỏi "Phở sài gòn", tool trả về "Không tìm thấy". Thay vì dừng lại, agent tự suy diễn "có thể tương tự Phở Hà Nội" rồi dùng dữ liệu của nhà hàng khác để trả lời.

### Log Source (`logs/2026-06-01.log`, dòng 30-32)

```json
{"event": "TOOL_CALL", "data": {
  "tool": "calc_order",
  "args": "Phở Hà Nội, phở bò, 2",
  "observation": "Món 'phở bò' không có trong menu Phở Hà Nội."
}}
{"event": "LLM_RESPONSE", "data": {
  "step": 1,
  "response": "Thought: Nhà hàng 'Phở Sài Gòn' không có → tôi sẽ dùng Phở Hà Nội vì có thể tương tự.\nAction: get_menu(Phở Hà Nội)"
}}
```

### Diagnosis

- **Lỗi 1:** Tool description không chỉ rõ tên món phải viết hoa đúng như menu → LLM tự normalize thành lowercase.
- **Lỗi 2:** System prompt v1 không có rule "không được dùng dữ liệu nhà hàng khác thay thế" → LLM áp dụng reasoning "nhà hàng tương tự" dựa trên common sense, không dựa trên dữ liệu thực.

### Solution (Agent v2 — `src/agent/agent.py:28-30`)

Thêm 2 rules vào system prompt:

```
- Tên món ăn phải viết đúng chính tả và viết hoa chữ cái đầu, ví dụ: "Phở bò", "Cơm tấm sườn".
- Nếu Observation trả về "Không tìm thấy", hãy thông báo ngay cho người dùng.
  KHÔNG được tự ý dùng dữ liệu của nhà hàng hoặc món ăn khác thay thế.
```

**Kết quả v2:** Agent test lại với "Phở sài gòn" → trả lời "Xin lỗi, không tìm thấy nhà hàng Phở Sài Gòn" ngay, không hallucinate.

**Lỗi 3 — Arithmetic error (Agent v2, phát hiện qua evaluate.py):**
Agent v2 tính sai tổng tiền — gọi đúng `calc_order` (110,000đ) và `estimate_delivery` (15,000đ) nhưng LLM tự cộng thành 130,000đ thay vì 125,000đ.

**Diagnosis:** LLM không đáng tin cậy với số học — dù có Observation chính xác, khi tổng hợp Final Answer vẫn có thể sai.

**Solution (Agent v3):** Thêm tool `calc_total(số1, số2)` và rule *"KHÔNG tự tính toán số học, chỉ dùng số từ Observation"* → LLM gọi `calc_total(110000, 15000)` → code tính → **125,000đ chính xác**.

**Kết quả v3:** 5/5 test cases PASS trên evaluate.py.

---

## III. Personal Insights: Chatbot vs ReAct (10 Points)

### 1. Reasoning — Vai trò của `Thought`

Chatbot trả lời trực tiếp dựa trên kiến thức chung: *"giá từ 50,000–80,000đ, phí ship 20,000–40,000đ, tổng dao động 120,000–200,000đ"* — không chính xác, không nhất quán.

Agent dùng `Thought` để lập kế hoạch từng bước: *"Cần biết giá → gọi get_menu → tính tiền → tính ship → cộng tổng"*. Kết quả: **125,000đ chính xác** (110k + 15k ship, cộng bằng `calc_total`) thay vì một khoảng ước lượng.

### 2. Reliability — Khi nào Chatbot thắng

Agent thực ra kém hơn Chatbot trong trường hợp câu hỏi đơn giản không cần dữ liệu:
- *"Phở bò ăn với gì?"* → Chatbot trả lời tốt, Agent mất thêm 1-2 bước vô ích
- *"Giờ mở cửa của nhà hàng?"* → Không có tool → Agent cũng trả lời sai như Chatbot
- **Latency:** Chatbot ~2.7s, Agent ~5-8s (vì gọi LLM nhiều lần)

### 3. Observation — Feedback loop

Observation là yếu tố then chốt tạo ra sự khác biệt. Khi `calc_order` trả về lỗi "Món 'phở bò' không có", agent nhận được signal cụ thể để retry với tên đúng — điều mà chatbot không thể làm vì không có feedback từ thực tế. Observation biến agent từ "nói chuyện" thành "hành động và học từ kết quả".

---

## IV. Future Improvements (5 Points)

- **Scalability:** Dùng tool registry thay vì hardcode TOOLS list — khi có 50+ tools, tự động load từ `src/tools/` và embed description vào vector DB để retrieval.
- **Safety:** Thêm input validation trong `_execute_tool()` — sanitize args trước khi truyền vào tool để tránh injection; giới hạn `max_steps=5` để không bill vô hạn.
- **Performance:** Cache kết quả `get_menu()` trong session — cùng nhà hàng không cần gọi tool 2 lần; dùng streaming để user thấy response nhanh hơn.
