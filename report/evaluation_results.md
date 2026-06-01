## Experiment 2: Chatbot vs Agent — Full Evaluation

| Case | Type | Input | Chatbot | Agent | Winner |
|:-----|:-----|:------|:--------|:------|:-------|
| 1 | simple | Menu Phở Hà Nội gồm những món gì?... | ❌ | ✅ | **Agent** |
| 2 | multi-step | 2 tô phở bò tại Phở Hà Nội ship về Quận 1 hết bao ... | ❌ | ✅ | **Agent** |
| 3 | multi-step | 1 phần cơm tấm sườn tại Cơm Tấm Sài Gòn ship về Bì... | ❌ | ✅ | **Agent** |
| 4 | error-handling | 2 tô phở bò tại Phở Sài Gòn hết bao nhiêu?... | ❌ | ✅ | **Agent** |
| 5 | simple | Bánh Mì Bà Lan có những món gì?... | ❌ | ✅ | **Agent** |

**Success Rate:** Chatbot 0/5 (0%) | Agent 5/5 (100%)
**Avg Latency:** Chatbot 1832ms | Agent 3020ms
**Avg Tokens:** Chatbot 143 tokens/call