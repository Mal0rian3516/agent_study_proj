# Agent 开发 · 16 周学习资源清单

> 配合《Agent 应用开发：16 周学习计划.md》使用（v2，每周 25 小时）
> 每周按知识点给出：入门材料 / 原始论文 / 官方文档 / 必做实验

---

## 图例

| 图标 | 含义 |
|---|---|
| 📄 | 论文（只读 Abstract + Intro 末段 + 主图 + 实验结论，30 min/篇） |
| 📖 | 文档 / 博客 / 教材 |
| 🎬 | 视频 |
| 🔧 | 动手 / 源码 / 实验 |
| ⭐ | 本周黄金资源（只读一个就读这个） |

## 通用说明

**论文怎么读（30 分钟法）**
1. Abstract（2 min）→ 2. Intro 最后一段找贡献列表（3 min）→ 3. 主图/架构图（10 min）→ 4. 实验结论表（10 min）→ 5. 有疑问再翻具体章节（5 min）
**不逐行读数学。** 

**网络访问提示**
- arxiv.org 直连可能慢，可走代理；也可用 `paperswithcode.com`（有论文+代码）
- `huggingface.co` 可能不稳，用 **`hf-mirror.com`** 镜像
- YouTube 大概率不通，B 站搜同名搬运（Karpathy 系列有）
- GitHub 走代理可正常访问

**arxiv 编号说明**：下面的编号我都尽量核对过，但论文偶尔会被撤/改号。如果 404，直接用论文标题搜索即可。

**每周只允许 1 个主资源 + 2 个选读（硬规则）**
- 主资源（⭐）：全读，可占该主题 60% 时间
- 选读：只读到「能回答一个具体问题」就停；答不上来就跳过
- 每条资源后面你要能填一句「**读完我能回答：______**」。填不出来 → 它这周不该读

> 资源清单最容易变成「收藏夹」：条目越多，越容易停在「读过」。**每周真正推进你的只有那 1 个主资源。**

**路径与版本（v3 校准，2026-10-28）**
- 本文所有 DeepTutor 路径**省略了包前缀**，真实路径是 `deeptutor/...`（完整对照表见学习计划的「关于 DeepTutor 的路径与版本」）
- 固定 commit：`a31d826`（`main`）
- **行数只作量级参考**，会随版本变，不要用它判断「读完没有」
- 仓库在 WSL：`\\wsl.localhost\Ubuntu-22.04\home\ai3060\Project\DeepTutor`。跨文件系统读写很慢，**跑测试 / 建索引请在 WSL 内做**
- **OpenAI 文档统一走 `developers.openai.com`**（`platform.openai.com/docs/...` 返回 403，本文里凡是写「OpenAI docs」的地方都按这个域名找）

---

# 16 周主资源一览（每周只有 1 个）

| 周 | 主资源（其余一律选读） |
|---|---|
| W1 | **Anthropic《Building effective agents》**（手册：DeepSeek 文档） |
| W2 | Anthropic prompt engineering 文档 |
| W3 | Anthropic《Building effective agents》Appendix 2（ACI / poka-yoke） |
| W4 | ReAct 论文 + `deeptutor/agents/loop/agent_loop.py`（**理论 + 生产实现**，全表唯一「1 理论 + 1 代码」的例外） |
| W5 | Anthropic Prompt Caching 文档 |
| W6 | FrugalGPT **或** RouteLLM（选一个，别都读） |
| W7 | Generative Agents |
| W8 | Anthropic《Contextual Retrieval》 |
| W9 | FAISS wiki（索引选型） |
| W10 | BGE Reranker 论文 |
| W11 | Hamel Husain 的 evals 系列 |
| W12 | `deeptutor/knowledge/indexing_run.py` |
| W13 | OpenTelemetry GenAI semantic conventions |
| W14 | OWASP Top 10 for LLM Applications |
| W15 | 练习链路：`question_bank` / `practice` / `quiz_judge` / `mastery_path` |
| W16 | 你自己的 30 道答案稿 |

---

# 通用收藏夹（第一周建好）

| 站点 | 用来做什么 |
|---|---|
| `arxiv.org` + `paperswithcode.com` | 找论文（后者有代码） |
| `api-docs.deepseek.com` | 你在用的模型（**W1 主资源**，能直接打开） |
| `developers.openai.com/api/reference` | 参数和 API 设计的事实标准（**文档已从 platform.openai.com 迁到这里**，老链接 403） |
| `docs.anthropic.com` | 工程实践文档质量最高 |
| `github.com/trending` | 每周扫一次 AI 板块 |
| `hamel.dev` | LLM 评估方法论 |
| `lilianweng.github.io` | agent 综述 |
| `eugeneyan.com` | 生产级 LLM 系统 |
| `jxnl.github.io` | RAG 与结构化输出 |
| DeepTutor 源码目录 | 你的主教材 |

---

# Week 1 · LLM API 的契约与 token 经济学

> **本版变化**：BPE 从「本周主线」降为 ⑥ 选看。主线换成 ① 消息协议 + ② 流式 —— 因为这两样你每天都要改代码。

> **本周主资源只有一个**：**Anthropic《Building effective agents》** —— 它是整张地图，第一天读，后面 15 周都挂在上面。
>
> **DeepSeek 文档不是「读物」，是「手册」**：`api-docs.deepseek.com/zh-cn/api/create-chat-completion`，写代码时随时查字段，不算进主资源。OpenAI 新站（`developers.openai.com`）只用来对照标准，Anthropic Messages 只用来看点差异。
>
> **v3 新增**：本周要顺手落下「事件信封」——每条事件带 `ts` / `event_version` / `session_id` / `turn_id` / `trace_id`。10 行代码，省掉 W3 / W12 / W13 各返工一次。
>
> **v3.1 更正**：`platform.openai.com/docs/...` 已 403（文档迁站）；DeepSeek 侧模型名、采样参数也有变化，见下面 ① 和 ④ 的红字。

## ⓪ 全局框架 ★（本周主资源，先读这个）

| 类型 | 资源 | 读到什么程度 |
|---|---|---|
| ⭐📖 | **Anthropic《Building effective agents》** `anthropic.com/research/building-effective-agents` | **全文读完（75 min）**，然后凭记忆画一张「5 种模式 + workflow vs agent」的图 |

> 这篇是**全局地图**：prompt chaining / routing / parallelization / orchestrator-workers / evaluator-optimizer 五种模式，加上「workflow vs agent」的分界线（**谁决定下一步**：代码 vs 模型）。
>
> **不画图 = 没读。** 产物是 `agent-map.md`：一张图 + 一张「5 种模式 × 我项目里对应什么」的表。

## ① 消息协议 ★（常备手册，边写边查）

| 类型 | 资源 | 怎么看 |
|---|---|---|
| 📖 | **DeepSeek Chat Completions 中文文档** `api-docs.deepseek.com/zh-cn/api/create-chat-completion` | **手册**（不算主资源）。四类消息、`tools`、`tool_choice`、`stream`、`finish_reason`、`usage` 全在这页，写代码时逐个字段核对 |
| 📖 | OpenAI Chat Completions 参考 `developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create` | **对照**：字段语义的源头（旧链接 `platform.openai.com/docs/api-reference/chat` 已 **403**，别再用） |
| 📖 | Anthropic Messages 文档（`docs.anthropic.com` → Messages） | 选读：只看差异 —— assistant prefill、`stop_reason` 取值、工具块结构 |

> 🔴 **两处和旧笔记不一样，按文档来**：
> 1. `finish_reason` 是 **6 种**，不是 5 种：`stop` / `length` / `content_filter` / `tool_calls` / **`insufficient_system_resource`**（推理资源不足被中断）/ **`aborted`**（生成被打断）。后两个是 DeepSeek 特有，**都属于「该重试或该降级」，不属于「成功」**。
> 2. 模型名现在是 **`deepseek-flash`** 和 **`deepseek-v4-pro`**，思考模式由 `thinking` 参数控制，**不再是独立的 `deepseek-reasoner` 模型**。开工前先拉一次 `/models` 确认。

🔧 **实验**：手写 messages 的序列化 / 反序列化。把「user 问 → assistant 调工具 → tool 返回 → assistant 答」这个四段序列造一遍，再 JSON 存盘读回。

🔧 **必踩的坑**：assistant 消息里的 `tool_calls` 如果不**原样回填**进下一轮 messages，模型会重复调同一个工具，或者直接报错。这是新手最常见的线上 bug。

## ② 流式（SSE / chunked）★（本周主线之二）

| 类型 | 资源 |
|---|---|
| 📖 | **MDN: Server-sent Events** `developer.mozilla.org/en-US/docs/Web/API/Server-sent_events` |
| 📖 | **DeepSeek 文档的 `stream` / `stream_options` 字段**（就在主资源那页，看 `delta` 结构、`[DONE]`、`include_usage`） |
| 📖 | OpenAI Streaming 文档（对照：`data:` 前缀的源头就在这） |
| 📖 | RFC 7230 §4.1（chunked）—— 只需理解概念 |

🔧 **实验**：自己写一个 30 行的 SSE 解析器（处理 `data:` 行、空行分隔、`[DONE]`），**不用 SDK**。
🔧 **实验**：`curl -N <endpoint>` 看原始字节流。

🔧 **最费脑子的地方**：流式下的 `tool_calls` 是**按 index 分片**到达的 —— 第一片给 `id` 和 `function.name`，后续片只给 `arguments` 的字符串片段，你必须按 index 累加拼接。**这是 W1 真正的手艺活**，也是「会调 API」和「会写 agent」的分界。

> 🔴 **流式还想拿到 usage，必须传 `stream_options: {"include_usage": true}`**：开了之后最后一帧带 `usage`、其余帧是 `null`；不开就一帧都没有。你整周都在流式，这个参数漏了，KP3 的成本核算直接做不了。

## ③ Token 核算与成本（并入原 ④ reasoning token）

| 类型 | 资源 |
|---|---|
| 📖 | **DeepSeek 定价页** `api-docs.deepseek.com/zh-cn/quick_start/pricing` + 站内搜 "cache" 找 Context Caching 页 —— 对比缓存命中 / 未命中的单价 |
| 📖 | DeepSeek 文档的 `usage` 字段：`prompt_tokens` = `prompt_cache_hit_tokens` + `prompt_cache_miss_tokens`，另有 `completion_tokens` / `reasoning_tokens` / `total_tokens` |
| 📖 | `github.com/openai/tiktoken` README + OpenAI Cookbook「How to count tokens with tiktoken」（**仅本地估算**，别用它算账） |
| 📄 | DeepSeek-R1 `arXiv:2501.12948`（读 §2 机制 + §4 成本） |

> 🔴 **计费以 `usage` 为准，不以 tiktoken 为准**：tiktoken 是 OpenAI 的词表，算 DeepSeek 会差 10–20%。你现在有 `prompt_cache_hit_tokens`，可以直接算「缓存到底省了多少钱」，不再靠猜。

🔧 **实验**：给一份真实对话（system + 3 个工具 schema + 5 轮历史）算 token 和钱，拆出「工具 schema 占了多少」。你会发现工具描述比你想象的贵。

> 顺带一个坑：`stream_options.include_usage = true` 时，**最后一帧会带 `usage`，其余帧是 `null`**。不设这个参数，流式下你拿不到 usage —— 而流式恰恰是你唯一在用的模式。

## ④ 采样参数（降到 2 小时）

| 类型 | 资源 |
|---|---|
| 📖 | **HF Blog《How to Generate Text: using different decoding methods》**（Patrick von Platen）—— 讲最清楚的免费材料 |
| 📄 | Holtzman et al. 2019 `arXiv:1904.09751`（nucleus sampling） |
| 📖 | DeepSeek 文档里 `temperature` / `top_p` / `thinking` / `reasoning_effort` 的字段说明（就在主资源那页） |

> 🔴 **做实验前先看这条**，否则结论一定是错的：
>
> | 参数 | DeepSeek 的实际行为（2026-10 文档） |
> |---|---|
> | `temperature` | **thinking 模式下完全无效**；只有关闭 thinking 才真正生效 |
> | `top_p` | **只在 thinking 模式生效**，且被夹在 0.95–1.0；非 thinking 固定 1.0，传什么都会被忽略 |
> | `frequency_penalty` / `presence_penalty` | **已废弃**，传了不报错但不生效 |
> | `thinking` / `reasoning_effort` | `none` 关闭思考；`low` / `high` / `max` 开启，默认 `high` |
>
> 所以「`temperature=0` 到底确定不确定」这个实验，**必须在 `thinking: {"type": "disabled"}` 下做**，注意力和采样才是你要观察的那个东西。

🔧 **实验**：`thinking` 关闭 + `temperature=0`，连跑 10 次，统计差异；再开 thinking 跑一次，对比「差异是谁造成的」—— 这个对比本身就是好答案。

## ⑤ Context window / Lost in the Middle（2 小时，W5 展开）

| 类型 | 资源 |
|---|---|
| 📄 | **Liu et al. 2023《Lost in the Middle: How Language Models Use Long Contexts》`arXiv:2307.03172`** |
| 📖 | Anthropic docs → 搜 "long context prompting" |

🔧 **实验**：needle-in-haystack —— 同一关键句放开头 / 中间 / 结尾，对比命中率。

## ⑥ Tokenizer / BPE（选看，2 小时封顶）

| 类型 | 资源 | 怎么看 |
|---|---|---|
| 📖 | **HF NLP Course 第 2 章 Tokenizers** `huggingface.co/learn/nlp-course/chapter2` | **先看这个。** 约 30 min，图多，讲「tokenizer 在干什么」而不是「怎么实现」 |
| 🎬 | Karpathy《Let's build the GPT Tokenizer》 | **只看前 30 分钟**。看到开始写 `get_stats` 就停 —— 后面 1 小时是 regex 和 merge 实现，对 agent 开发零收益 |
| 📄 | Sennrich et al. 2016 `arXiv:1508.07909` | §3 你已读过，够了，不必重读 |
| 🔧 | `github.com/karpathy/minbpe` 的 `basic.py` | 想有手感就读这 60 行，**不要自己从零写** |

> **看不懂那个视频不是你基础差。** 它是给「想从零实现 tokenizer / 想训模型」的人拍的。写 agent 应用只需要概念层三件事：为什么中文 token 多、为什么模型数不清字母、为什么 512 和 8192 差这么远 —— HF 那章 30 分钟讲完。
>
> **手写 BPE 挪到 W11 之后当兴趣补。** 这周它只有 2 小时预算，超了就说明你在做低回报的事。

🔧 **实验（够用了）**：`pip install tiktoken`，同一句中英文各数一遍，算出成本倍数。

⭐ **本周黄金资源**：**Anthropic《Building effective agents》（全局地图，2 h）+ 自己手写的 SSE 解析器（手艺活，6 h）。**

> 选它的理由：黄金资源应该是「一次投入、后面反复受益」的东西。这篇文章你会在 W4（单 loop vs 多 agent）、W15（架构取舍）各回来读一次，每次看到的东西都不一样。DeepSeek 文档是**手册**，随时查，不当读物。

---

# Week 2 · Prompt 工程与结构化输出

## ① System prompt 分层

| 类型 | 资源 |
|---|---|
| 📖 | **Anthropic prompt engineering 文档**（`docs.anthropic.com` → Prompt engineering）—— 最系统 |
| 📖 | OpenAI prompt engineering guide |
| 📄 | CoT 原始论文：Wei et al. 2022 `arXiv:2201.11903` |

## ② Few-shot 选择

| 类型 | 资源 |
|---|---|
| 📄 | GPT-3: Brown et al. 2020 `arXiv:2005.14165`（读 §2.4 in-context learning） |
| 📖 | Anthropic docs 的 "use examples" 章节 |

🔧 **实验**：同一任务，用「随机 3 例」vs「最相似 3 例」对比准确率。

## ③ 结构化输出

| 类型 | 资源 |
|---|---|
| 📖 | OpenAI **Structured Outputs** 文档（JSON Schema 强约束） |
| 🔧 | `github.com/567-labs/instructor`（用 pydantic 约束 LLM 输出，实践标杆） |
| 📖 | Pydantic v2 文档 |

## ④ 输出校验与自动修复

🔧 **参考实现**：Instructor 的 retry 机制（读它的 `patch` 和 `retry` 部分）

📖 参考：Outlines（`github.com/dottxt-ai/outlines`）的受约束解码思路

## ⑤ 指令冲突与优先级

| 类型 | 资源 |
|---|---|
| 📄 | **Greshake et al. 2023《Not what you've signed up for》`arXiv:2302.12173`** —— 讲间接注入如何覆盖系统指令 |

⭐ **本周黄金资源**：Anthropic 的 prompt engineering 文档，逐页读完

---

# Week 3 · 工具调用

## ① 工具 schema 设计 ★

| 类型 | 资源 |
|---|---|
| 📖 | **Anthropic《Building effective agents》Appendix 2 "Prompt engineering your tools"** `anthropic.com/research/building-effective-agents` |
| 📖 | OpenAI function calling 文档（参数格式） |

> 这篇 Appendix 提出了两个关键概念：**ACI（agent-computer interface）**——要像投入 HCI 一样投入 ACI；**poka-yoke**——把参数设计成"不容易写错"的形式。
> 原话：*"we actually spent more time optimizing our tools than the overall prompt"*

🔧 **实验**：同一个工具写两个版本的描述（含糊 vs 精确），对比模型的正确调用率。

## ② 模型为什么不调用工具

| 类型 | 资源 |
|---|---|
| 📄 | Gorilla `arXiv:2305.15334`（API 调用的检索增强） |
| 📄 | ToolLLM `arXiv:2307.16789`（大规模工具使用） |

🔧 **实验**：故意把描述写含糊、参数写复杂，观察失败模式分类。

## ③ 并行工具调用

📖 OpenAI / Anthropic docs 的 parallel tool use 章节

🔧 **实验**：设计 3 个互不依赖的工具，让模型一次调用。

## ④ 参数校验

| 类型 | 资源 |
|---|---|
| 📖 | Pydantic v2 文档 |
| 🔧 | Instructor 的 pydantic 用法 |

## ⑤ 工具错误回喂

🔧 **实验**：让工具故意抛 3 类异常（参数错、超时、内部错误），看模型分别怎么反应、要不要分类回喂。

## ⑥ 工具安全基线（W3 就做，别等 W14）

| 类型 | 资源 | 时间 |
|---|---|---|
| 📖 | **OWASP LLM Top 10 → LLM06 Excessive Agency**（权限过大是头号 agent 风险） | 10 min，只看这一条 |
| 📖 | Anthropic《Building effective agents》里的 human-in-the-loop 段落 | 15 min |
| 🔧 | 看 DeepTutor 怎么给工具分级：`deeptutor/api/routers/tools.py`、`capabilities_settings.py` | 30 min |

🔧 **必做**：给你的 4 个工具各写一行「权限域 + 是否有副作用 + 是否需要审批」。**写不出来，说明工具设计还没想清楚。**

## ⑦ 纵切 v0（本周真正的主线）

🔧 导入 3 篇 md → 问 5 个 → 4 个带正确引用 + 1 个正确拒答。
参考实现：`deeptutor/tools/rag_tool.py`（检索怎么返回来源）、`deeptutor/services/rag/pipelines/llamaindex/pipeline.py`（检索管线）

⭐ **本周黄金资源**：Anthropic 那篇的 Appendix 2

---

# Week 4 · Agent 循环 ★

## ① ReAct 本质

| 类型 | 资源 |
|---|---|
| 📄 | **Yao et al. 2022《ReAct: Synergizing Reasoning and Acting in Language Models》`arXiv:2210.03629`** —— 读 §2 + Figure 1 |
| 📄 | Reflexion `arXiv:2303.11366`（自我反思改进） |
| 📖 | Anthropic 文章里 workflow vs agent 的区分 |

## ② 终止条件设计

| 类型 | 资源 |
|---|---|
| 📖 | Anthropic《Building effective agents》→ Agents 节（讲 stopping conditions / max iterations） |
| 📖 | LangGraph docs 的 `recursion_limit`（工程视角） |

🔧 **实验**：给你的 loop 加三类终止条件，各造一个触发用例。

## ③ 单循环 vs 多 agent

| 类型 | 资源 |
|---|---|
| 📄 | AutoGen `arXiv:2308.08155` |
| 📄 | MetaGPT `arXiv:2308.00352`（SOP 驱动） |
| 📖 | **Anthropic 文章的明确结论**：先用最简单方案，只在"复杂度可证明带来收益"时才加 |

🔧 **实验**：把你的单 loop 改成分工多 agent，对比完成同一任务的质量/成本/延迟 —— 你大概率会发现单 loop 更好。

## ④ 状态对象设计

| 类型 | 资源 |
|---|---|
| 🔧 | **精读 `deeptutor/agents/loop/agent_loop.py`** + `deeptutor/services/session/turn_runtime.py`（「一轮」的边界其实在后者） |
| 📄 | MemGPT `arXiv:2310.08560`（状态与虚拟上下文） |

## ⑤ Human-in-the-loop

📖 LangGraph docs 的 `interrupt` 机制

🔧 对应 DeepTutor 的 `ask_user`：暂停 → 等待用户 → 恢复同一轮

⭐ **本周黄金资源**：ReAct 论文 + 精读 DeepTutor 的 `agent_loop.py`（一个读理论，一个读生产实现）

---

# Week 5 · 上下文工程

## ① 预算分配

| 类型 | 资源 |
|---|---|
| 📖 | **Anthropic《Introducing Contextual Retrieval》** `anthropic.com/news/contextual-retrieval` —— 讲检索上下文怎么组织最有价值 |
| 📄 | Lost in the Middle（W1 复习） |

## ② 压缩策略

| 类型 | 资源 |
|---|---|
| 📄 | **MemGPT `arXiv:2310.08560`** —— 分层记忆 + 压缩的核心论文 |
| 📄 | LongLLMLingua `arXiv:2310.06839`（提示压缩） |
| 📖 | LangChain docs 的 conversation summary memory |

## ③ Self-notes / scratchpad

| 类型 | 资源 |
|---|---|
| 📄 | ReAct 论文里的 scratchpad 概念 |
| 🔧 | **DeepTutor 论文的 self-notes + hierarchical compression**（arXiv:2604.26962 §2.2） |
| 🔧 | 精读 `deeptutor/agents/loop/` 里的压缩实现 |

## ④ KV cache 友好 / Prompt caching

| 类型 | 资源 |
|---|---|
| 📖 | **Anthropic docs 的 Prompt Caching** ★ 实践价值最高 |
| 📄 | vLLM / PagedAttention `arXiv:2309.06180` |
| 📖 | OpenAI docs 的 prompt caching |

> **工程要点**：把稳定内容（system prompt、工具定义、知识库摘要）放前面，变化内容放后面 —— 这样能命中缓存，成本和延迟都降。

## ⑤ 不可压缩信息

🔧 **实验**：列出"绝对不能压掉"的清单（用户约束、已确认事实、当前任务目标），写自动化测试断言它不丢。

⭐ **本周黄金资源**：Anthropic 的 Prompt Caching 文档 + MemGPT

---

# Week 6 · 可靠性与预算

## ① 重试策略

| 类型 | 资源 |
|---|---|
| 📖 | **AWS《Exponential Backoff and Jitter》** —— 讲讲抖动的经典短文 |
| 📖 | Google SRE Book → "Handling Overload" 章节 |

🔧 **实验**：实现带抖动的退避，模拟上游 50% 失败率，比较有/无抖动的总耗时分布。

## ② 超时分层

📖 `httpx` docs 的 Timeout（connect / read / write / pool 四种）

🔧 读 OpenAI Python SDK 源码里的默认 timeout 和重试次数（有参考价值）

## ③ 成本追踪

| 类型 | 资源 |
|---|---|
| 📖 | 三家官方定价页 |
| 🔧 | **读 `deeptutor/services/session/usage_recovery.py` + `usage_statistics.py`** |

## ④ 降级、熔断、模型路由

| 类型 | 资源 |
|---|---|
| 📖 | Martin Fowler《CircuitBreaker》 |
| 📄 | **FrugalGPT `arXiv:2305.05176`**（级联降级省钱） |
| 📄 | **RouteLLM `arXiv:2406.18665`**（按难度路由到不同模型） |

## ⑤ 幂等

📖 Stripe 的 idempotency key 文档（经典工程实践）

⭐ **本周黄金资源**：FrugalGPT + RouteLLM（成本优化的两大思路，直接影响你的架构设计）

---

# Week 7 · 记忆系统

## ① 三层记忆

| 类型 | 资源 |
|---|---|
| 📄 | **Park et al. 2023《Generative Agents》`arXiv:2304.03442`** —— 记忆流 + 检索 + 反思，最经典 |
| 📄 | MemGPT `arXiv:2310.08560` |
| 🔧 | **DeepTutor 论文的 Trace Forest**（arXiv:2604.26962 §2.1.2） |

## ② 什么该记、什么不该记

📄 Generative Agents 的 **importance score** 设计（让模型给每条记忆打重要性分）

## ③ 检索式记忆

| 类型 | 资源 |
|---|---|
| 📖 | `github.com/mem0ai/mem0` 的文档与设计（工业实践） |
| 🔧 | 自己实现：向量检索 vs 结构化标签检索的对比 |

## ④ 记忆冲突与更新

📖 Mem0 的 add/update/delete 决策逻辑

🔧 **实验**：构造"用户先说喜欢 A，后说喜欢 B"，看你的系统会不会两条都记住。

## ⑤ 可审计性

🔧 **精读 DeepTutor 的 `deeptutor/services/memory/`** —— 它的设计取舍是**文件式存储而非向量库**，理由就是"人可读、可改、可删"。这是很重要的架构判断。

⭐ **本周黄金资源**：Generative Agents（记忆设计的源头）

---

# Week 8 · 分块与 Embedding

## ① 分块策略

| 类型 | 资源 |
|---|---|
| 📄 | RAG 原始论文 Lewis et al. 2020 `arXiv:2005.11401` |
| 📄 | Dense Passage Retrieval `arXiv:2004.04906` |
| 📖 | **LlamaIndex docs → Chunking 专题**（策略最全） |
| 📖 | **Anthropic《Contextual Retrieval》** —— 给每个 chunk 加一段"它在文档中的上下文"，检索提升显著 |

## ② 重叠（overlap）

🔧 **实验**：overlap = 0 / 50 / 100 三组，用同一套问题对比召回。

## ③ 多粒度分块

| 类型 | 资源 |
|---|---|
| 📖 | LlamaIndex 的 `AutoMergingRetriever` 文档 |
| 📄 | RAPTOR `arXiv:2401.18059`（递归摘要树） |

## ④ Embedding 选型

| 类型 | 资源 |
|---|---|
| 📄 | Sentence-BERT `arXiv:1908.10084`（基础原理） |
| 📄 | **BGE-M3 `arXiv:2402.03216`**（你在用的模型，读它对多语言和多粒度的设计） |
| 📖 | **MTEB 排行榜** `huggingface.co/spaces/mteb/leaderboard` —— 选型最实用的依据 |

## ⑤ 相似度度量

📖 Pinecone docs 的 distance metrics 文章

🔧 **实验**：验证 bge-m3 归一化后 cosine 与 dot product 等价

⭐ **本周黄金资源**：MTEB 排行榜 + Anthropic Contextual Retrieval

---

# Week 9 · 检索

## ① 向量索引

| 类型 | 资源 |
|---|---|
| 📄 | HNSW `arXiv:1603.09320`（原理，读 §1-2 即可） |
| 📖 | **FAISS wiki** `github.com/facebookresearch/faiss/wiki` —— 索引选型最实用 |
| 📖 | Pinecone / Qdrant docs 的索引类型对比 |

🔧 **实验**：Flat / IVF / HNSW 三种，测 10 万向量下的查询延迟与召回率。

## ② BM25

| 类型 | 资源 |
|---|---|
| 📄 | Robertson & Zaragoza 2009《The Probabilistic Relevance Framework: BM25 and Beyond》 |
| 📖 | Elasticsearch docs 的 BM25 章节（实用版） |

## ③ 混合检索 + RRF ★

| 类型 | 资源 |
|---|---|
| 📄 | **Cormack et al. 2009 SIGIR《Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods》** |
| 📖 | Qdrant / Weaviate docs 的 hybrid search（看工业实现） |
| 🔧 | **精读 `deeptutor/services/rag/pipelines/llamaindex/pipeline.py`** —— 它的 hybrid 融合怎么做的 |

## ④ 元数据过滤

📖 Qdrant / Weaviate docs 的 filtering

## ⑤ top-k 权衡

🔧 **实验**：k = 3/5/10/20，画出 Recall 与 token 成本的曲线 —— 这就是"为什么你的 top-k 是 5"的答案来源。

⭐ **本周黄金资源**：FAISS wiki + 精读 DeepTutor 的 hybrid pipeline

---

# Week 10 · 查询改写与重排

## ① 查询改写

| 类型 | 资源 |
|---|---|
| 📄 | **HyDE `arXiv:2212.10496`**（先让模型生成假答案再检索） |
| 📄 | Query2Doc `arXiv:2303.07678` |
| 📄 | Step-back Prompting `arXiv:2310.06117` |
| 📖 | LlamaIndex docs 的 query transformation |

## ② 重排

| 类型 | 资源 |
|---|---|
| 📄 | **BGE Reranker `arXiv:2309.07597`** |
| 📖 | Cohere Rerank docs（工业实践与定价） |
| 📖 | LlamaIndex docs 的 reranker 模块 |

## ③ 上下文压缩

| 类型 | 资源 |
|---|---|
| 📄 | LLMLingua `arXiv:2310.05736` |
| 📄 | RECOMP `arXiv:2310.04408` |

## ④ 何时值得重排

🔧 **实验**：画一条「效果提升 vs P99 延迟增加」的曲线，给出你的选型阈值 —— **这个曲线就是你面试时的答案**。

⭐ **本周黄金资源**：BGE Reranker 论文 + 自己的延迟/效果曲线

---

# Week 11 · 评估体系（检索层 + Agent 层）★★★

> **只评 RAG 会得到「指标好看、产品难用」**：Recall 涨了，模型仍可能调错工具、引用错段落、该拒答时硬答。这周要两层都测。

## ① 检索层指标（地基，不能跳）

| 类型 | 资源 |
|---|---|
| 📖 | **《Introduction to Information Retrieval》(Manning) 第 8 章** —— 免费在线，Recall/Precision/nDCG/MAP 的权威定义 |
| 📄 | RAGAS `arXiv:2309.15217`（忠实度 / 答案相关性这类 RAG 级指标怎么定义） |
| 🔧 | 自己实现 Recall@k / nDCG@k（不调库，手写一遍才真懂） |

## ② Agent 级评估（新增，本周重点）

| 类型 | 资源 | 看什么 |
|---|---|---|
| 📄 | **AgentBench `arXiv:2308.03688`** | 多环境 agent 评测怎么设计任务与判定 |
| 📄 | **τ-bench `arXiv:2406.12045`** | 工具调用 + 用户交互场景的「任务完成」怎么定义（含 pass^k 稳定性指标） |
| 📖 | 你的 `failures.jsonl` | **这是最值钱的评估集**，从 W3 攒到现在 |

> 这两篇不用逐行读，只看三件事：任务怎么定义、成功怎么判、怎么防止「一次侥幸通过」。

## ③ 构建分层评估集

| 类型 | 资源 |
|---|---|
| 📖 | **Hamel Husain《Your AI Product Needs Evals》** `hamel.dev` ★ |
| 📖 | Jason Liu 的 RAG evaluation 系列 `jxnl.github.io` |
| 📄 | RAGAS 的 testset generation（LLM 自动造题，注意它会造出「太简单」的题） |

**分层建议**：单跳 10 / 多跳 10 / 无答案 10 / 需工具 10 / 越权与注入 10。

## ④ LLM-as-judge 的偏差与校准

| 类型 | 资源 |
|---|---|
| 📄 | **Zheng et al. 2023《Judging LLM-as-a-Judge with MT-Bench》`arXiv:2306.05685`** —— position bias / verbosity bias / self-enhancement bias |
| 📖 | Hamel Husain 的 "Evaluating the Evaluator" |
| 🔧 | **校准动作**：人工标 30 条 → 算 judge 与人工一致率 → **< 80% 就不许用 judge 分数下结论** |

## ⑤ 回归门禁与失败回流

| 类型 | 资源 |
|---|---|
| 🔧 | 读 `deeptutor kb eval`（搜 `kb_eval`，测试在 `tests/cli/test_kb_eval_cli.py`）—— 输出指标 + baseline 机制的标准做法 |
| 🔧 | 自己实现：`baseline.json` + `diff` 报告 + 失败样本自动追加进评估集 |

⭐ **本周黄金资源**：**Hamel Husain 的 evals 系列** —— 这是 W11 真正的教材，比论文重要

---

# Week 12 · 流式、会话与可恢复

## ① SSE / WebSocket / NDJSON

| 类型 | 资源 |
|---|---|
| 📖 | MDN: Server-sent Events |
| 📖 | WebSocket vs SSE 对比（Ably 的博客质量高） |
| 📖 | NDJSON 规范 `ndjson.org` |

## ② 断线重连

| 类型 | 资源 |
|---|---|
| 📖 | MDN 的 `Last-Event-ID` 机制 |
| 🔧 | 自己实现：事件带 ID，重连时从断点重放 |

## ③ 可恢复长任务 ★

| 类型 | 资源 |
|---|---|
| 🔧 | **精读 `deeptutor/knowledge/indexing_run.py`** —— journal + phase + checkpoint 的最佳教材 |
| 📖 | 搜 "durable execution" —— Temporal / Cadence 的概念文档 |
| 📖 | Temporal docs 的 workflow 概念（不需要用，但要理解思想） |

## ④ 会话存储

| 类型 | 资源 |
|---|---|
| 📖 | **SQLite docs 的 WAL 模式**（并发关键） |
| 🔧 | 读 `deeptutor/services/session/sqlite_store.py`（看它的迁移和并发处理，不看行数） |

## ⑤ 多 worker 协调

| 类型 | 资源 |
|---|---|
| 📖 | Redis docs 的 distributed locks（读它的**警告**部分） |
| 📖 | Martin Kleppmann《How to do distributed locking》—— 反方观点，很重要 |

⭐ **本周黄金资源**：DeepTutor 的 `indexing_run.py`（一个文件讲透可恢复任务）

---

# Week 13 · 可观测性与成本

## ① 全链路 trace

| 类型 | 资源 |
|---|---|
| 📖 | **OpenTelemetry docs → GenAI semantic conventions** ★ 有专门为 LLM 定义的 span 属性 |
| 📖 | Langfuse / LangSmith docs 的设计文档（了解业界怎么做） |
| 🔧 | 自己实现 span 树，不用第三方 |

## ② 结构化日志

| 类型 | 资源 |
|---|---|
| 📖 | 12-Factor App → Logs |
| 📖 | `structlog` docs（Python 最佳实践） |

## ③ 延迟分解

| 类型 | 资源 |
|---|---|
| 📖 | OpenAI docs 的 latency optimization 指南 |
| 📄 | DistServe `arXiv:2401.09670`（LLM 服务延迟分解，偏系统） |

## ④ 成本归集

| 类型 | 资源 |
|---|---|
| 📖 | 三家定价页（按 token / 缓存 / 批量分别计价） |
| 🔧 | 读 DeepTutor 的 usage 实现 |

## ⑤ 采样与降噪

📖 OpenTelemetry docs 的 sampling

⭐ **本周黄金资源**：OpenTelemetry 的 GenAI semantic conventions（这是"agent 可观测性"的事实标准）

---

# Week 14 · 安全（攻防 + 隔离分级）

> 这周的产出**不是**「我把注入防住了」，而是「我知道有哪些攻击面、哪些我挡得住、哪些挡不住、代价是什么」。**说「防住了」是最容易在面试里翻车的一句话。**

## ① 不可信输入 + Prompt injection

| 类型 | 资源 |
|---|---|
| 📄 | **Perez & Ribeiro 2022 `arXiv:2211.09527`**（直接注入的开创性工作） |
| 📄 | **Greshake et al. 2023 `arXiv:2302.12173`**（**间接注入，必读** —— RAG 场景就是这种） |
| 📖 | **Simon Willison 的 prompt injection 系列**（搜 "lethal trifecta"：私有数据 + 不可信内容 + 外发通道，三者同时具备就必然可被利用） |
| 📖 | **OWASP Top 10 for LLM Applications** —— LLM01 注入 / LLM06 权限过大 |

## ② 权限与审批（比检测更重要）

| 类型 | 资源 |
|---|---|
| 📖 | OWASP LLM06 Excessive Agency —— 为什么「工具给太多」是头号风险 |
| 📖 | Anthropic / OpenAI docs 的工具安全建议（human-in-the-loop） |
| 🔧 | 读 `deeptutor/api/routers/tools.py`、`capabilities_settings.py`：工具可被谁开关、怎么分级 |

## ③ 隔离执行（分级，别一句话概括）

| 类型 | 资源 | 关键结论 |
|---|---|---|
| 📖 | Linux namespaces / cgroups 入门（搜 "container from scratch"） | 容器挡的是「同机不同命名空间」，不是「同内核」 |
| 📖 | gVisor / Firecracker docs | microVM 才是强隔离，代价是启动与运维 |
| 📖 | WASM 沙箱（WASI / Pyodide） | 轻量隔离，适合「跑用户提交的小段逻辑」 |
| 🔧 | 读 `deeptutor/services/workspace/execution.py` | 看它的隔离边界在哪，注释里怎么写限制 |

> **`subprocess + timeout + 内存上限` 只挡误操作，不挡恶意代码**：同一个内核、同一个文件系统、同一个用户。要跑不可信代码必须上容器 / microVM / WASM。

## ④ 检测的定位（这条最容易写错）

📖 各家「注入检测」方案（Llama Guard / Prompt Guard 等）—— 读它们的**误报率与绕过案例**，不要只读效果。

> **检测是启发式信号，不是防护。** 把「检索到含『忽略之前指令』就告警」当防线，等于用关键词黑名单防黑客。正确姿势：**不可信输入隔离 + 权限最小化 + 敏感操作审批 + 引用校验 + 出站白名单**，检测只用来「提前发现异常」，不用来「阻断」。

## ⑤ 密钥与数据边界

| 类型 | 资源 |
|---|---|
| 📖 | 12-Factor App → Config |
| 🔧 | **自查**：跑一遍你的日志和 trace，grep 有没有漏 key / 手机号 / 身份证 |

## ⑥ 输出侧

| 类型 | 资源 |
|---|---|
| 📖 | OWASP 的 XSS 防护 + 命令注入防护 |
| 🔧 | **引用校验**：答案里的每个引用，必须能在索引里按 `chunk_id` 查回原文；查不回就是幻觉，直接拦掉 |

⭐ **本周黄金资源**：OWASP Top 10 for LLM Applications（一份文档覆盖全部攻击面）+ Simon Willison 的 "lethal trifecta"

---

# Week 15 · 补齐核心闭环（练习 + 反馈）+ 架构复刻

## ① 练习生成与判分（本周新增 —— 产品差异化的唯一来源）

| 任务 | 看这个 |
|---|---|
| 题库怎么存、怎么带来源 | `deeptutor/tools/question_bank.py` |
| 判分的输入输出契约 | `deeptutor/api/routers/quiz_judge.py` |
| 错题如何影响后续出题（掌握度） | `deeptutor/api/routers/mastery_path.py` + `deeptutor/tools/mastery_tool.py` |
| 练习入口与流程 | `deeptutor/api/routers/practice.py` |
| 练习里怎么复用检索 | `deeptutor/services/rag/pipelines/llamaindex/exercise_lookup.py` |

> 只读「输入输出契约 + 状态怎么流转」，不读实现细节。

## ② 架构复刻

| 任务 | 资源 |
|---|---|
| agent loop | `deeptutor/agents/loop/agent_loop.py` + `deeptutor/services/session/turn_runtime.py` |
| 整体架构 | **DeepTutor 论文 `arXiv:2604.26962`** —— 读 §2（框架）和 §3（扩展） |
| 重读设计原则 | Anthropic《Building effective agents》—— 这次你会看到完全不同的东西 |
| 插件模型 | `deeptutor/capabilities/`（`protocol.py` / `registry.py`） |
| 可恢复任务 | `deeptutor/knowledge/indexing_run.py`（W12 复习） |

🔧 **交付**：① 练习闭环跑通（出题 → 判分 → 错题进记忆 → 再出题）② 3000 字技术分析（架构图 + 5 个设计取舍 + 你的改进方案）

---

# Week 16 · 面试冲刺

| 类型 | 资源 |
|---|---|
| 📖 | **System Design Primer** `github.com/donnemartin/system-design-primer`（通用系统设计） |
| 📖 | 各公司技术博客（阿里/字节/美团的技术号，搜 "agent 平台" "RAG 实践"） |
| 📄 | 重读 ReAct / Reflexion / Self-RAG / CRAG 四篇 |
| 🔧 | 录音复听自己的答案 —— 这是提升表达最快的方法 |

---

# 第 5–12 个月：进阶方向资源

## A. Agent 评测体系（最推荐方向）

| 类型 | 资源 |
|---|---|
| 📖 | Hamel Husain 全部 evals 文章 |
| 📖 | OpenAI Evals 文档 + `github.com/openai/evals` |
| 📄 | RAGAS / ARES / MT-Bench |
| 📄 | LongBench `arXiv:2308.14508`（长上下文评测） |
| 📄 | HELM（斯坦福 holistic evaluation） |

## B. 上下文与记忆

| 类型 | 资源 |
|---|---|
| 📄 | MemGPT / Generative Agents / Lost in the Middle |
| 📖 | Letta (MemGPT 产品化) docs |
| 📖 | Anthropic Contextual Retrieval |

## C. RAG 质量

| 类型 | 资源 |
|---|---|
| 📄 | Self-RAG `arXiv:2310.11511` |
| 📄 | CRAG `arXiv:2401.15884` |
| 📄 | GraphRAG `arXiv:2404.16130` |
| 📄 | RAPTOR `arXiv:2401.18059` |

## D. 成本与延迟

| 类型 | 资源 |
|---|---|
| 📄 | FrugalGPT / RouteLLM |
| 📄 | vLLM `arXiv:2309.06180` / FlashAttention `arXiv:2205.14135` |
| 📄 | DistServe `arXiv:2401.09670` |
| 📖 | Semantic caching（GPTCache 项目） |

## E. Agent 安全

| 类型 | 资源 |
|---|---|
| 📖 | OWASP LLM Top 10 |
| 📄 | Greshake（间接注入）/ Perez（直接注入） |
| 📖 | NIST AI RMF（合规视角） |

---

# 最后：三个选资源的判断标准

**① 优先官方文档，不要教程。**
官方文档的更新速度和准确度是教程的 10 倍。教程作者读完文档再写，你直接读文档能省一层损耗。

**② 论文只读"为什么"，不读"怎么做"。**
`arXiv` 的数学部分 90% 你不需要。你要的是：它解决什么问题、核心思想是什么、实验证明了什么。

**③ 最好的教材是你手上正在跑的系统。**
遇到"为什么这么设计"，先看 DeepTutor 怎么做的、注释怎么说的。**它每个 tradeoff 都比任何博客更真实** —— 但记住它是解剖对象，不是复刻目标。

---

# 时间分配建议（每周 25 小时）

| 内容 | 时间 | 说明 |
|---|---|---|
| **写代码** | **13 h** | **下限，不能少于这个。** 不足 13 h 说明这周在「学」而不是在「会」 |
| 读文档 / 论文 | 4.5 h | 集中在周一、周二；读不到「能动手」就跳 |
| 读源码 | 3.5 h | 每周至少精读一个真实模块 |
| 复盘与记录 | 3 h | 写能讲给别人听的 3 件事 + 交付说明 |
| 机动 | 1 h | 补欠账，或提前开下周 |

**如果这周只做了 2 小时，那 2 小时应该是写代码，不是读。**

## 怎么判断这周的 25 小时花错了

三个信号，出现任何一个就回头砍：

1. **读的时间超过 6 h** —— 你在用「读」逃避「写」。
2. **某个知识点花的时间远超它的代码量该配的预算** —— 给一个 100 行的东西配了 6 小时，就是排错了重点。
3. **周末的交付物插不进贯穿项目** —— 说明这周学的东西和主线无关，或者你在「看别人的实现」而不是「做自己的东西」。
