
# Group Report: Lab 3 - Production-Grade Agentic System

- **Team Name**: Ho Duc Minh
- **Team Members**: Ho Duc Minh
- **Deployment Date**: 2026-06-01

---

## 1. Executive Summary

Agent đặt đồ ăn Việt xây dựng trên kiến trúc ReAct với 3 tools mock data. So với chatbot baseline, agent giải quyết được 100% test cases multi-step với câu trả lời chính xác.

- **Success Rate:** Chatbot 0/5 (0%) | Agent v3 5/5 (100%)
- **Key Outcome:** Agent giải quyết chính xác 100% câu hỏi trên 5 test cases trong khi Chatbot thất bại toàn bộ do không có dữ liệu thật. Agent cần thêm `calc_total` tool ở v3 để ngăn LLM tự tính sai số học.

---

## 2. System Architecture & Tooling

### 2.1 ReAct Loop Implementation

```
User Input
    ↓
[AGENT] get_system_prompt() → build prompt với tool descriptions + rules
    ↓
[LLM] generate(conversation, system_prompt)
    ↓
Parse response:
  ├── "Final Answer:" → return kết quả
  ├── "Action: tool(args)" → _execute_tool() → append Observation → lặp lại
  └── Không parse được → append response → lặp lại
    ↓
[Logger] log_event mỗi bước (AGENT_START, LLM_RESPONSE, TOOL_CALL, AGENT_END)
```

### 2.2 Tool Definitions

| Tool Name | Input Format | Use Case |
|:---|:---|:---|
| `get_menu` | `string` — tên nhà hàng | Tra menu và giá các món |
| `calc_order` | `string` — "nhà hàng, món, số lượng" | Tính tổng tiền đơn hàng |
| `estimate_delivery` | `string` — "nhà hàng, địa chỉ" | Tính phí và thời gian giao hàng |
| `calc_total` | `string` — "số1, số2, ..." | Cộng tổng các số tiền (thêm ở v3) |

### 2.3 LLM Providers Used

- **Primary:** GPT-4o (OpenAI)
- **Secondary (Backup):** Gemini 1.5 Flash (configured, không test trong lab này)

---

## 3. Telemetry & Performance Dashboard

Dữ liệu từ `logs/2026-06-01.log`:

| Metric | Chatbot | Agent v1 | Agent v2 | Agent v3 |
|:---|:---|:---|:---|:---|
| Success Rate | 0/5 (0%) | 2/5 (40%) | 3/5 (60%) | **5/5 (100%)** |
| Avg Latency | ~1,750ms | ~7,800ms | ~3,600ms | ~3,300ms |
| Avg Steps (multi-step) | 1 | 3 | 2 | 4 |
| Avg Tokens/call | ~148 | ~350 | ~280 | ~250 |
| Hallucination rate | Cao | 2 loại lỗi | 0 hallucination | 0 |

> Agent v3 thêm `calc_total` tool buộc LLM dùng tool để cộng số thay vì tự tính → loại bỏ arithmetic errors.

---

## 4. Root Cause Analysis (RCA) - Failure Traces

### Case Study 1: Case-Sensitive Mismatch (Agent v1)

- **Input:** "2 tô phở bò tại Phở Hà Nội ship về Quận 1 hết bao nhiêu?"
- **Observation:** Agent gọi `calc_order(Phở Hà Nội, phở bò, 2)` → `"Món 'phở bò' không có trong menu"`
- **Root Cause:** Tool description không nêu rõ tên món phải viết hoa đúng chính xác như menu. LLM tự normalize tên món sang lowercase.
- **Log (dòng 30-31):**
```json
{"event": "TOOL_CALL", "data": {"tool": "calc_order", "args": "Phở Hà Nội, phở bò, 2", "observation": "Món 'phở bò' không có trong menu Phở Hà Nội."}}
```

### Case Study 2: Hallucination — Wrong Restaurant Substitution (Agent v1)

- **Input:** "2 tô phở bò tại Phở sài gòn hết bao nhiêu"
- **Observation:** `get_menu("Phở Sài Gòn")` → "Không tìm thấy". Agent suy diễn "có thể tương tự Phở Hà Nội" → dùng dữ liệu sai → trả về kết quả của nhà hàng khác
- **Root Cause:** System prompt v1 không có rule cấm thay thế dữ liệu. LLM áp dụng "common sense reasoning" thay vì tuân thủ dữ liệu thực tế.
- **Log (dòng 41-44):**
```json
{"event": "TOOL_CALL", "data": {"tool": "get_menu", "args": "Phở Sài Gòn", "observation": "Không tìm thấy nhà hàng 'Phở Sài Gòn'."}}
{"event": "LLM_RESPONSE", "data": {"response": "Thought: Nhà hàng Phở Sài Gòn không có → tôi sẽ dùng Phở Hà Nội vì có thể tương tự.\nAction: get_menu(Phở Hà Nội)"}}
```

---

## 5. Ablation Studies & Experiments

### Experiment 1: Agent v1 → v2 → v3 (Ablation)

| Version | Thay đổi | Success Rate | Vấn đề còn lại |
|:---|:---|:---|:---|
| v1 | Baseline | 2/5 (40%) | Case-sensitive mismatch + hallucinate nhà hàng |
| v2 | +2 rules system prompt | 3/5 (60%) | LLM tự tính sai số học |
| v3 | +tool `calc_total` | **5/5 (100%)** | — |

**v1 → v2:** Thêm rule "tên món viết hoa" + "không thay thế nhà hàng" → giảm hallucination.
**v2 → v3:** Thêm `calc_total` tool → LLM không tự cộng số nữa, gọi tool → kết quả chính xác.

### Experiment 2: Chatbot vs Agent v3 (Full Evaluation)

| Case | Type | Chatbot | Agent | Winner |
|:---|:---|:---|:---|:---|
| Menu Phở Hà Nội gồm gì? | simple | ❌ Bịa menu | ✅ Đúng giá | **Agent** |
| 2 tô phở bò ship Q1? | multi-step | ❌ Ước tính sai | ✅ 125,000đ | **Agent** |
| Cơm tấm sườn ship Bình Dương? | multi-step | ❌ Không biết | ✅ 85,000đ | **Agent** |
| Nhà hàng không tồn tại | error-handling | ❌ Bịa giá | ✅ Báo lỗi rõ | **Agent** |
| Menu Bánh Mì Bà Lan? | simple | ❌ Không có dữ liệu | ✅ Đúng menu | **Agent** |

**Success Rate:** Chatbot 0/5 (0%) | Agent 5/5 (100%)
**Avg Latency:** Chatbot ~1,750ms | Agent ~3,300ms

---

## 6. Production Readiness Review

- **Security:** Args từ LLM nên được sanitize trước khi truyền vào tool — hiện tại chưa validate, có thể bị prompt injection nếu user nhập tên nhà hàng chứa ký tự đặc biệt.
- **Guardrails:** `max_steps=5` đã được implement để tránh infinite loop và overbilling. Cần thêm timeout per-step cho production.
- **Scaling:** Với 50+ tools, thay TOOLS list bằng vector retrieval (Tool RAG) để agent chỉ nhận descriptions của tools liên quan. Chuyển sang LangGraph cho workflows phức tạp hơn (branching, parallel tool calls).
