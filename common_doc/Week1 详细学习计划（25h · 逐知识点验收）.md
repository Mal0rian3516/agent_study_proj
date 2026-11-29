# Week 1 详细学习计划 · LLM API 的契约与 token 经济学

> 配套：[16 周学习计划](<Agent 应用开发：16 周学习计划.md>) · [资源清单 W1](<Agent 开发 · 16 周学习资源清单.md>)
> 本周总预算：**25 小时**（周一–周五各 3.5 h，周六 4.5 h，周日 3 h）
> 一句话目标：**把「调模型」从魔法变成可测量的工程** —— 能自己拼消息、自己解流、自己算钱。
> 日历：本周一 = 2026-10-26。若从别的日子开工，整体顺延，**守「7 天 25 小时」，不要守周几**。

---

## 0. 先看这张总账

| # | 知识点 | 等级 | 重要性 | 用时 | 落在 |
|---|---|---|---|---|---|
| **KP0** | **全局框架：agent 系统的 5 种模式** | L2 | **P0** ★★★★☆ | **2.0 h** | 周一 2.0 |
| KP1 | 消息协议（role / `tool_calls` / `finish_reason`） | L4 | **P0** ★★★★★ | **5.5 h** | 周一 1.5 + 周二 3.0 + 周三 1.0 |
| KP2 | 流式（SSE、取消、**分片拼接**） | L4 | **P0** ★★★★★ | **6.5 h** | 周二 0.5 + 周三 2.5 + 周四 3.5 |
| KP3 | Token 核算与成本 | L3 | **P0** ★★★★☆ | **4.0 h** | 周五 3.5 + 周六 0.5 |
| KP4 | 采样参数 | L3 | P2 ★★★☆☆ | **1.5 h** | 周六 1.5 |
| KP5 | Context window / lost in the middle | L2 | P2 ★★★☆☆ | **1.5 h** | 周六 1.5 |
| KP6 | Thinking 开关 / reasoning token 与计费 | L2 | P2 ★★☆☆☆ | **1.0 h** | 周日 1.0 |
| KP7 | BPE 原理（概念层，选看） | L2 | P3 ★★☆☆☆ | **1.0 h** | 周六 1.0 |
| — | 验收 + 复盘 + 交付文档 | — | — | **2.0 h** | 周日 2.0 |
| | **合计** | | | **25.0 h** | |

### 重要性怎么定的（和你日常工作挂钩）

| 标注 | 含义 | 判断依据 |
|---|---|---|
| **P0** | 每天写、写错就是线上故障 | KP1 漏填 `tool_calls` → 模型死循环；KP2 拼错分片 → 工具参数永远是残缺 JSON |
| P2 | 配置项 / 概念层，几乎不写代码 | KP4 是改配置；KP5 是脑子里的一张图；KP6 是选模型 |
| P3 | 选看，1–2 小时封顶 | KP7 你一年不会手写一次 |

### 本周三道门（不过就别进 Week 2）

| 门 | 判定 | 不过怎么办 |
|---|---|---|
| **门 A** | `pytest -q` 全绿：序列化往返、分片拼接、SSE 切断还原 | 重做对应模块，最多再给 3 小时 |
| **门 B** | 端到端能跑：真实对话 → 流式打印 → 工具调用 → 结果回填 → 第二轮 → **会话事件落盘（带 `session_id` / `turn_id` / `trace_id`）** | 加 2 小时调试 |
| **门 C** | 10 道闭卷题答对 8 道（答案在附录 A） | 回读对应知识点 |

---

## 0.5 开工准备（第一天的头 10 分钟，不计入 25 h）

```bash
python -m venv .venv && .venv\Scripts\activate
pip install httpx pytest pytest-asyncio tiktoken python-dotenv
git init
printf ".venv/\n.env\n__pycache__/\n" > .gitignore
mkdir week1
```

- `.env` 里放 `DEEPSEEK_API_KEY`，**从第一天起就不许把 key 写进代码或日志**（W14 会检查这一点）。
- **开工第一件事：拉一次 `/models`，把当前可用模型名抄进 `NOTES.md`。** 模型名是会变的（写这份计划时是 `deepseek-flash` / `deepseek-v4-pro`），文档和笔记都可能滞后，**只有接口返回的列表是真的**。
- 建一个 `README.md` 就开始写，别留到最后。**这周的产物会一路用到 W15 的作品集**，从第一天起就当正式项目写。
- 建一个 `BLOCKERS.md`：卡住超过 20 分钟的问题记一行，周日集中查。**不要在现场死磕**，那是最容易吃掉 25 小时的地方。

---

## 1. 七天日程（精确到时段，含完成标志）

> 时段从你开工时刻起算，`0:00` = 当天第一分钟。**每天最后 10 分钟从当天最后一段里挤出来**写 3 条复盘；总账里的 1.5 h「复盘 + 文档」是周日集中复盘 + 写交付 README 的时间。

### D1 周一 · 3.5 h · 先看地图（2.0）+ 消息协议 I（1.5）

> **本周第一件事不是写代码，是拿到全局地图。** 后面 15 周学的每个东西，都挂在这张图上；没有图的细节，学完就散。

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–2:00 | 120 | 读 **Anthropic《Building effective agents》** 全文，画一张「5 种模式 + workflow vs agent」的图 | 一张图 + 一句「这 5 种我后面哪周各用一次」 |
| 2:00–3:10 | 70 | 读三份 API 文档（**DeepSeek 40** 主 / OpenAI 20 对照 / Anthropic 10 选读），**边读边写** role × 字段矩阵 | `NOTES.md` 里有一张 4 行 3 列的矩阵 |
| 3:10–3:30 | 20 | 写下 KP1 三个问题的**初答**（允许答错，D2 再回来推翻） | 三句话 |

**今天必须有的东西**：`agent-map.md`（那张图）、`NOTES.md`（矩阵 + 三句话）

### D2 周二 · 3.5 h · 消息协议 II：把结构写出来

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–1:30 | 90 | 写 `messages.py`：`Message` / `ToolCall` 数据类 + `to_api()` / `from_api()`；跑通 text / one_tool 两个 case 往返 | 两个 case 往返相等 |
| 1:30–2:30 | 60 | 造四段序列：`user → assistant(tool_calls) → tool → assistant`；**故意漏掉 `tool_calls` 回填**，看真实报错 | 报错信息原文 |
| 2:30–3:00 | 30 | 写 `finish_reason` 语义表（**6 种取值** × 该继续 / 该重试 / 该停） | `NOTES.md` 表格 |
| 3:00–3:30 | 30 | 读 MDN SSE + DeepSeek 文档的 `stream` / `stream_options` 字段 | 三件事 + 知道怎么拿 usage |

**今天必须有的东西**：`messages.py`、`cases/text.json`、`cases/one_tool.json`、`finish_reason` 表

### D3 周三 · 3.5 h · 消息协议收尾（1.0）+ 流式 II（2.5）

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–0:45 | 45 | 实现「安全裁剪」：按条数截断时不切断配对 | 截断后 `validate_sequence()` 不抛 |
| 0:45–1:00 | 15 | 补 `parallel_tools` / `tool_error` 两个 case + 全量断言 | `pytest -q` 全绿 |
| 1:00–1:30 | 30 | `curl -N` 抓真实流（**带 `include_usage`**），存 fixture | `fixtures/stream_raw.txt` 里能搜到 `usage` |
| 1:30–3:00 | 90 | 写 `sse.py`：`iter_events()` | 能从 fixture 还原 30+ 事件 |
| 3:00–3:30 | 30 | 接上打印，第一次看到字一个个出来 | 终端能流式输出 |

**今天必须有的东西**：`trim_history()`、`fixtures/stream_raw.txt`、`sse.py`

### D4 周四 · 3.5 h · 流式 III：切断、分片、取消

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–0:45 | 45 | 造「一个事件被切成两半」的用例（手工把一行拦腰截断） | 解析器不崩、事件数不变 |
| 0:45–1:30 | 45 | 写 `splice.py`：按 `index` 累加 `tool_calls` | 单工具 case 拼出合法 JSON |
| 1:30–2:15 | 45 | 两个工具**交错**到达的 case + 取消 / 超时 / TTFT 计时 | 交错拼对；取消后连接关闭 |
| 2:15–3:30 | 75 | 边界收尾：注释行、多行 `data:`、`[DONE]` 残留；记 TTFT 中位数（5 次） | 全过 + 一个数字 |

**今天必须有的东西**：`splice.py`、`test_sse.py`、`NOTES.md` 里的 TTFT 数字

### D5 周五 · 3.5 h · Token：先算清，再省钱

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–0:45 | 45 | 读 tiktoken README，跑中英文 token 对比（**只当量级参考**，以 `usage` 为准） | 一组真实数字 |
| 0:45–1:30 | 45 | 读 DeepSeek 定价页 `api-docs.deepseek.com/zh-cn/quick_start/pricing` + 站内搜 "cache" 的 Context Caching 页，写成本公式 | 公式 + 两个单价 |
| 1:30–2:50 | 80 | 写 `cost.py` 的 `estimate()`，拆出工具 schema 占比 | 能算出一份对话的 token 构成 |
| 2:50–3:30 | 40 | 写 `actual()` 对 `usage` 四个字段，记录与 estimate 的差异 | 差异表 |

### D6 周六 · 4.5 h · Token 收尾（0.5）+ 采样（1.5）+ Context（1.5）+ BPE（1.0）

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–0:30 | 30 | 把 estimate 与 actual 压到 5% 内，压不下去就解释差在哪 | 一句结论 + 数字 |
| 0:30–1:15 | 45 | 读 HF《How to Generate Text》，写参数作用表 | 表 + 一句「顺序」总结 |
| 1:15–2:00 | 45 | **`thinking` 关闭 + `temperature=0`** 跑 10 次；再开 thinking 跑 10 次做对比 | 两组差异 + 归因 |
| 2:00–3:15 | 75 | 读 Lost in the Middle + needle 实验（关键句放头/中/尾 × 各 5 次） | 一张 3 行结果表 |
| 3:15–4:30 | 75 | BPE：HF Ch2 Tokenizers 30min + tiktoken 中英数字 + 写 300 字 | `tokenizer.md` |

> **周六没有大段代码，是设计如此**：两个 P0 模块（6 h + 6 h）已经把周一到周五吃满。周六全是「读 + 小实验」，输出是一张表或一段结论。

### D7 周日 · 3.0 h · Thinking 开关（1.0）+ 验收与文档（2.0）

| 时段 | 分钟 | 做什么 | 完成标志 |
|---|---|---|---|
| 0:00–1:00 | 60 | Thinking 开/关对比：`reasoning_tokens` 占比、耗时、答案质量；写判断表 | 一张 5 行表 |
| 1:00–1:30 | 30 | 端到端冒烟：真实对话跑通三个模块 | 门 B 通过 |
| 1:30–2:20 | 50 | 跑 4 条验收命令 + 10 道闭卷题 | 得分记录 |
| 2:20–3:00 | 40 | 写交付 README + 复盘 3 条 + **回填三个问题的正确答案** | 文档 + 对照表 |

---

## 2. 逐知识点详解

---

### KP0 · 全局框架：agent 系统的 5 种模式 ★P0 · L2 · 2.0 h

**一句话**：先拿地图，再走细节。没有地图，后面 15 周学的全是碎片。

**为什么它值 P0（哪怕只有 2 小时）**：这是**唯一一个「一次投入、后面 15 周反复受益」**的知识点。你后面每学一个东西（工具、上下文、检索、评估），都要回答「它在系统里的哪个位置」。没有这张图，W5 的压缩和 W11 的评估在你脑子里是并列的两件事；有了图，它们是同一条链上的两个环节。

**带着三个问题读**
1. workflow 和 agent 的分界线到底在哪？（提示：谁决定下一步）
2. 5 种模式里，哪几种我现在就能写、哪几种必须有工具才成立？
3. 我这个「文档辅导 Agent」，按 Anthropic 的判定，应该落在哪一档？

#### 必须掌握（读完能说出来）

| 模式 | 一句话 | 我项目里对应什么 |
|---|---|---|
| Prompt chaining | 固定步骤串联，每步的输出是下一步的输入 | W2 的「抽取 → 校验 → 修复」就是 |
| Routing | 先分类，再分派给不同处理 | W6 的模型路由（reasoning 开/关） |
| Parallelization | 并发跑多个子任务，再汇总 | W3 的并行工具调用 |
| Orchestrator-workers | 一个主控动态拆任务、分给子 agent | 我大概率**不需要**（W4 会验证） |
| Evaluator-optimizer | 一个生成、一个评分，循环到达标 | W11 的 judge + 重试 |

**还要能说清一条结论**（Anthropic 的原话大意）：**先用最简单的方案；只有在「复杂度能证明带来收益」时才加**。这条结论会在 W4（单 loop vs 多 agent）和 W15（架构取舍）各用一次。

#### 输入（严格 2 小时）

| 材料 | 时间 | 读法 |
|---|---|---|
| Anthropic《Building effective agents》`anthropic.com/research/building-effective-agents` | 75 min | **全文读一遍**，这是本周主资源 |
| 画图 | 45 min | 不看原文，凭记忆画出 5 种模式 + 分界线，再回去对照补漏 |

#### 怎么检测

**产物门**：`agent-map.md` — 一张图 + 一张「5 种模式 × 我项目里对应什么」的表。

**口头门（3 个，30 秒内答完）**
1. 5 种模式里，哪一种最容易「为了复杂而复杂」？（答：orchestrator-workers）
2. workflow 和 agent 的分界线是什么？（答：**谁决定下一步** —— 代码决定 vs 模型决定）
3. 我的项目第一版该用哪一种？（答：prompt chaining + routing，**先不要 agent**）

> **坑**：把这篇当「教程」读，读完觉得「哦有 5 种」就过去了。**不画图 = 没读。** 图是你以后每次卡住时回来看的东西。

---

### KP1 · 消息协议 ★P0 · L4 · 5.5 h

**一句话**：模型不接受「一段话」，只接受**一个有序的 message 列表**；这个列表的结构错了，工具调用就会静默失效。

**为什么这周必须到 L4**：这是 agent 的地基。W4 的 agent loop 每一轮都在改这个列表，W5 的上下文压缩在裁剪这个列表，W12 的可恢复在持久化这个列表。这里理解错，后面四周全是错上加错。

**带着三个问题学（D1 开工前先各写一句）**
1. 一次工具调用，`messages` 里到底多了几条消息？分别是哪几条？
2. 如果我把 `tool` 消息的内容塞进一条 `user` 消息（`"Observation: 北京晴"`），会发生什么？
3. `finish_reason` 有几种取值？每一种决定我的循环该继续还是该停？

#### 必须掌握

**第一层 · 能说清（口头，30 秒内）**

| 要能说 | 判据 |
|---|---|
| 四种 role 的语义 | `system` 全局约束 / `user` 人类输入 / `assistant` 模型输出（可含 `tool_calls`）/ `tool` 工具结果（必须带 `tool_call_id`） |
| 工具调用一圈的消息序列 | `user` → `assistant(content=null, tool_calls=[...])` → `tool(tool_call_id, content)` × N → `assistant(content=最终答案)` |
| 为什么 `tool` 必须紧跟 | 模型靠「`assistant` 声明要调什么 + 紧接着的结果」建立因果；顺序乱了要么 400，要么模型重复调 |
| `assistant` 消息的两种形态 | 要么有 `content`，要么有 `tool_calls`，要么两者都有（少数实现）；**不能都没有** |
| `finish_reason` 的 6 种取值 | `stop`（正常）· `length`（截断）· `content_filter`（被过滤）· `tool_calls`（要执行工具）· `insufficient_system_resource`（推理资源不足，**重试**）· `aborted`（被打断，**重试或告知用户**）。**后两种绝不能当成功处理** |

**第二层 · 能写出**

| 要能写 | 代码量级 | 产物 |
|---|---|---|
| `Message` / `ToolCall` 数据类 | 40–60 行 | `messages.py` |
| 与 OpenAI 兼容 JSON 的双向转换（无损） | 30 行 | `to_api()` / `from_api()` |
| 顺序校验器：抓到 4 类坏序列 | 30 行 | `validate_sequence()` |
| 安全裁剪：按预算截断但不切断配对 | 40 行 | `trim_history()` |

**第三层 · 能判断（这才是 L4）**

- 历史太长要截断时，**从哪一条开始删是安全的**？给定「必须保留 system + 最近 3 轮」，你能说出为什么不能按条数硬切。
- 并行工具调用返回顺序和请求顺序不一致，你要不要重排？为什么？
- 同一轮里模型调了 3 个工具、其中 1 个失败，失败的要不要回填？回填的 `content` 该写什么？

#### 输入（1.5 h）

| 材料 | 看什么 | 时间 | 读法 |
|---|---|---|---|
| **DeepSeek Chat Completions 中文文档** `api-docs.deepseek.com/zh-cn/api/create-chat-completion` | 四类消息的字段、`tools` / `tool_choice`、`finish_reason` 枚举、`usage` | 50 min | **主资源，全读**（能直接打开，且是你真在跑的模型） |
| OpenAI Chat Completions 参考 `developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create` | 对照：字段语义的源头 | 25 min | 对照，只看和 DeepSeek 不一致的地方 |
| Anthropic Messages 文档 | 差异：assistant prefill、`stop_reason` 取值 | 15 min | 选读：只回答一句「它和 OpenAI 的 role 约束差在哪」 |

> 主资源是 DeepSeek 那份。旧笔记里的 `platform.openai.com/docs/api-reference/chat` **已经 403**（OpenAI 把文档迁到 `developers.openai.com` 了），别再去那个地址。另两份是**查**的，读完答不上「差在哪」就跳过。

> 只读「字段和约束」，不读示例代码。示例代码会替你思考。

#### 动手（4.5 h）

```
week1/
├── messages.py          # Message / ToolCall / to_api / from_api / validate_sequence / trim_history
├── cases/
│   ├── text.json        # 纯文本一轮
│   ├── one_tool.json    # 单工具调用的完整四段
│   ├── parallel_tools.json  # 两个工具并行，返回顺序与请求相反
│   └── tool_error.json  # 工具报错的回填
├── test_messages.py
└── NOTES.md
```

**骨架（照这个签名写，肉自己填）**

```python
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str          # 原始 JSON 字符串，不要提前 parse（可能不完整）

@dataclass
class Message:
    role: Role
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_call_id: str | None = None      # 仅 role == "tool"

    def to_api(self) -> dict[str, Any]: ...
    @classmethod
    def from_api(cls, d: dict[str, Any]) -> "Message": ...


def validate_sequence(msgs: list[Message]) -> None:
    """违反约束就 raise，消息里要写清楚是哪一条坏了。
    必须能抓到 4 类：
    1. tool 消息的 tool_call_id 找不到对应的 assistant.tool_calls
    2. assistant 有 tool_calls，但后面没有足够的 tool 消息
    3. tool 消息出现在 assistant 之前
    4. assistant 既无 content 又无 tool_calls
    """

def trim_history(msgs: list[Message], keep_rounds: int) -> list[Message]:
    """按轮次保留，绝不切断 assistant(tool_calls) 与 tool 的配对。"""
```

#### 怎么检测（这是关键，别跳过）

**代码门（3 个断言，必须绿）**

```python
def test_roundtrip_all_cases():
    for f in ["text", "one_tool", "parallel_tools", "tool_error"]:
        raw = json.load(open(f"cases/{f}.json"))
        got = [Message.from_api(m) for m in raw]
        assert [m.to_api() for m in got] == raw      # 无损往返，字段顺序也要一致

def test_missing_tool_result_raises():
    bad = [user("天气"), assistant_tool_call("c1", "get_weather")]
    with pytest.raises(ValueError, match="c1"):
        validate_sequence(bad)

def test_trim_never_splits_pair():
    msgs = build_long_history(rounds=10)          # 每轮都带工具调用
    out = trim_history(msgs, keep_rounds=3)
    validate_sequence(out)                        # 不抛就算过
    assert out[0].role == "system"
```

**真实网络门（1 个，必须做）**

故意构造一个**漏回填**的序列（有 `assistant(tool_calls)` 但没有 `tool` 消息）发给真实 API，**把错误信息原文记进 `NOTES.md`**。

> 为什么必须做这一步：你需要亲眼看到服务端的报错文本长什么样。以后线上日志里出现这段，你要能在 5 秒内认出来。

**口头门（闭卷，不看代码）**

1. 一次工具调用，`messages` 里多了几条？分别是什么？
2. `tool` 消息的 `tool_call_id` 和 `assistant` 的 `id` 不一致会怎样？
3. `finish_reason == "length"` 时你该做什么？（答：不是成功，是截断 —— 要么重试更短，要么提示用户，绝不能当正常结果返回）

#### 常见坑（背下来）

| # | 坑 | 后果 |
|---|---|---|
| 1 | `assistant` 的 `content` 是 `null` 且有 `tool_calls`，序列化时写成 `""` | 部分服务端 400 |
| 2 | `tool_call_id` 大小写/空格不一致 | 400 或模型重复调用 |
| 3 | 并行工具返回顺序被打乱后按位置配对 | 结果张冠李戴，且**不会报错** |
| 4 | 按条数截断历史，切断配对 | 400 `tool_calls must be followed by tool messages` |
| 5 | 把工具结果写成 `user` 消息（`"Observation: ..."`） | 那是 ReAct 文本模式，不是 function calling；混用会污染模型行为 |
| 6 | 失败的工具不回填 | 模型卡在原地重试同一个工具 |

---

### KP2 · 流式 ★P0 · L4 · 6.5 h

**一句话**：流式不是「把结果分批打印」，是**在字节流上重建一个结构化事件序列** —— 而工具参数是**字符串分片**到达的，你必须自己拼。

**为什么这周必须到 L4**：agent 应用的第一体验指标就是首 token 延迟。W4 的 loop 如果不支持流式，用户要盯着白屏 20 秒；W12 的断线续传本质就是「把事件流变成可重放的日志」。

**带着三个问题学**
1. SSE 是传输协议还是内容格式？和 chunked 是什么关系？
2. 为什么工具调用的 `arguments` 会分成好几片？我怎么知道哪片属于哪个工具？
3. 用户关掉页面，我 `await resp.aclose()` 了，服务端还会计费吗？

#### 必须掌握

**第一层 · 能说清**

| 要能说 | 判据 |
|---|---|
| SSE 帧格式 | `event:` / `data:` / `id:` 字段 + **空行分帧** + 多行 `data:` 用 `\n` 拼 |
| SSE vs chunked | SSE 是**内容格式**，chunked 是**传输编码**，两者正交、可叠加；SSE 通常跑在 HTTP 长连接里 |
| `data: [DONE]` | 结束标记，收到就停，不要继续解析 |
| 注释行 | 以 `:` 开头（如 `: keep-alive`），直接跳过 |
| 分包现实 | TCP 会把任意位置切开，**一个事件可能横跨两个 chunk** |

**第二层 · 能写出**

| 要能写 | 代码量级 | 产物 |
|---|---|---|
| SSE 解析器（`bytes` → 事件） | 30–45 行 | `sse.py::iter_events()` |
| 流式工具参数拼接 | 30 行 | `splice.py::accumulate()` |
| 带取消/超时/TTFT 的客户端 | 60 行 | `stream_client.py` |
| 离线重放测试 | 20 行 | `test_sse.py` |

**第三层 · 能判断**

- 边界应该按 `\n` 还是按 `\n\n` 缓冲？两种写法的 bug 分别长什么样？
- 取消之后，连接层面的清理要做哪三步（`task.cancel` → `resp.aclose()` → `client.aclose()`）？
- 如果服务端 30 秒不发任何字节（不是断开），你怎么区分「慢」和「死」？（答：读超时 + 心跳/注释行）

#### 输入（1.0 h）

| 材料 | 看什么 | 时间 |
|---|---|---|
| MDN Server-sent Events | 帧格式那一节，别看 `EventSource` API | 30 min |
| DeepSeek 文档的 `stream` / `stream_options` 字段 | `data:` 前缀、`delta` 结构、`[DONE]`、`include_usage` | 20 min |
| RFC 7230 §4.1 | 只需要知道 chunked 是长度前缀 + 分块结束 | 10 min |

#### 动手（5.0 h）

**核心接口（签名给你，实现自己写）**

```python
async def iter_events(resp: httpx.Response) -> AsyncIterator[dict]:
    """产出 {"event": str | None, "data": str, "id": str | None}
    必须满足：
      - data 多行用 "\n" 拼接
      - 空行代表一帧结束
      - ":" 开头的注释行忽略
      - data == "[DONE]" 时正常终止（不要当成普通事件产出）
      - 一个事件被 TCP 切成两半（缓冲未到 "\\n\\n"）时不产出、不崩
    """

def accumulate(chunks: Iterable[dict]) -> list[ToolCall]:
    """按 index 归并 delta.tool_calls。
    规则：
      - index 首次出现时新建，id/name 只在首片有值
      - arguments 是字符串片段，必须 +=，不能替换
      - 后片的 id 为 None 时不要覆盖已有的 id
    """
```

**fixture 是本周最有价值的资产**

```bash
curl -N -s https://api.deepseek.com/chat/completions \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"model":"deepseek-flash","stream":true,"stream_options":{"include_usage":true},
       "messages":[{"role":"user","content":"北京天气怎么样"}]}' \
  > fixtures/stream_raw.txt
```

一条带工具调用的流更值得抓 —— 如果没有，就**手工造**一份：把 `arguments` 拆成 3 段，`index` 分别是 0 和 1，交错排列。**造得出来，说明你真的理解了。**

#### 怎么检测

**代码门（3 个，必须绿）**

```python
def test_event_split_across_chunks():
    raw = open("fixtures/stream_raw.txt", "rb").read()
    # 在随机的 "\n\n" 之间插入切分点，模拟 TCP 分包
    for cut in range(1, len(raw)):
        events = parse_bytes(raw[:cut]) + parse_bytes(raw[cut:])
        assert len(events) == baseline_count     # 每一个切分点都必须成立

def test_argument_assembly():
    chunks = interleaved_stream()               # 两个工具、参数交错
    got = accumulate(chunks)
    assert json.loads(got[0].arguments) == {"city": "北京", "unit": "c"}

def test_cancel_releases_connection():
    # 启动流 → 读 2 个事件 → cancel → aclose
    assert resp.is_closed
```

**性能门（1 个）**

记录 **TTFT**（首 token 延迟）与 **总时长**，写进 `NOTES.md`。用同一个 prompt 跑 5 次，给出中位数。

> 这两个数字以后会出现在你的面试答案里：「首 token 800ms，生成 120 字，总 3.2 秒」比「挺快的」值钱一百倍。

**口头门**

1. SSE 和 chunked 是什么关系？
2. 一个 `data:` 事件被切成两半，你的解析器怎么不崩？
3. 工具参数为什么是字符串分片，不是完整 JSON？
4. 取消后不做 `aclose()` 会怎样？（连接泄漏进池，下一次请求可能卡在池耗尽上）

#### 事件信封（10 行代码，别省）

> **v3 新增要求**：贯穿项目的三条约定之一是「每条事件都带上下文」。这 10 行现在写，W12（续跑）、W13（trace）、W3（会话落盘）都不用返工；不写，那三周各要改一次。
>
> **不额外占预算**：这 10 行算在 KP2 的 6 h 里，25 h 不变。

```python
@dataclass
class Event:
    ts: str                 # ISO8601
    event_version: int      # 从 1 开始；以后加字段就 +1，老数据还能读
    session_id: str
    turn_id: str
    trace_id: str
    kind: str               # token / tool_call / tool_result / done / error
    payload: dict
```

**验收断言（2 条，5 分钟能写完）**

```python
def test_event_has_envelope():
    ev = make_event(kind="token", payload={"text": "北"})
    for f in ("ts", "event_version", "session_id", "turn_id", "trace_id"):
        assert getattr(ev, f), f"事件缺 {f}"

def test_events_filterable_by_session():
    events = [make_event(session_id="s1"), make_event(session_id="s2")]
    assert [e for e in events if e.session_id == "s1"].__len__() == 1
```

> 注意：`tenant_id` 本周可以先预留字段不填（W12 多租户才用），但**字段位置要留出来** —— 加字段比改结构便宜。

#### 常见坑

| # | 坑 | 后果 |
|---|---|---|
| 1 | 用 `resp.text` / `resp.read()` | 阻塞到流结束，完全不流式 |
| 2 | 按 `\n` 切行就解析，不缓冲到 `\n\n` | 长事件被误切，JSON 解析失败 |
| 3 | `arguments` 用 `=` 而不是 `+=` | 只剩最后一片，参数永远缺字段 |
| 4 | 后片 `id` 为 `None` 时覆盖了前面 | 工具调用 id 变成 null，回填失败 |
| 5 | 忽略 `[DONE]` 之后的残留字节 | 偶发 `json.loads("")` 崩溃 |
| 6 | 取消不 `aclose()` | 连接池泄漏，并发一高就挂 |
| 7 | 把 SSE 注释行 `: keep-alive` 当数据 | 解析异常 |

---

### KP3 · Token 核算与成本 ★P0 · L3 · 4.0 h

**一句话**：你能算清楚一次请求的钱，才算真正「工程化」了这个模型调用。

**为什么重要**：W6 做预算熔断、W13 做成本归集，全都依赖这周定义的**计数口径**。口径错了，后面所有优化都是在优化一个错误的数。

**带着三个问题学**
1. 一次 agent 请求的 input token 由哪几部分组成？哪部分最容易被漏算？
2. `tiktoken` 算 DeepSeek 的 token，准吗？不准的时候以谁为准？
3. 缓存命中为什么便宜？我做什么能让命中率变高？

#### 必须掌握

**第一层**

| 要能说 | 判据 |
|---|---|
| token 的构成 | `system` + **`tools` schema（最容易漏）** + `history` + 本轮输入 + 输出（+ reasoning） |
| 计数权威 | 计费以 API 返回的 `usage` 为准；`tiktoken` 只是本地估算 |
| **`usage` 的 4 个字段** | `prompt_tokens`（= `prompt_cache_hit_tokens` + `prompt_cache_miss_tokens`）· `completion_tokens` · `reasoning_tokens` · `total_tokens` |
| **流式下怎么拿到 `usage`** | 必须传 `stream_options: {"include_usage": true}`；否则流式响应里根本没有 usage —— 而你这周全程都在流式 |
| 为什么中文贵 | 同一段信息量，中文的 token 数通常是英文的 1.5–2 倍（按你的实测填） |
| 缓存定价 | 命中缓存的 input 单价远低于未命中；**前缀稳定**才能命中 |

**第二层 · 能写出**

```python
@dataclass
class Cost:
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    reasoning_tokens: int = 0
    money: float = 0.0

def estimate(messages: list[Message], tools: list[dict], model: str) -> Cost:
    """不调 API 的本地估算。tools 的 JSON 序列化也要算进去。"""

def actual(usage: dict, model: str) -> Cost:
    """从 API 的 usage 字段算真实成本。"""

def compare(est: Cost, act: Cost) -> str:
    """返回差异报告，方便你调口径。"""
```

**第三层 · 能判断**

- 5 个工具、每个 schema 200 token，一轮对话调用 3 次工具 —— `tools` 这部分一共花了多少 token？（很多人算出 1000，实际是 3 × 1000 = 3000，因为**每次请求都要重发**）
- 要让缓存命中，system prompt 和 tools 的顺序能不能变？（不能，变了前缀就变了）
- 同样的内容，一次给 2000 token 和分两次给 1000 token，哪个贵？为什么？

#### 动手（4.0 h）

1. 用 3 个真实场景算 token 构成表：① 纯问答 ② 单工具调用 ③ 5 轮带 3 工具的会话
2. 把 `estimate` 和 `actual` 的差异压到 5% 以内，压不下去就解释清楚差在哪
3. 算出「工具 schema 占 input 的百分比」—— 这个数字通常让人吃惊
4. 对比缓存命中/未命中的单价，写出「让前缀稳定」的三条具体做法

#### 怎么检测

**代码门**

```python
def test_estimate_close_to_actual():
    est = estimate(msgs, tools, "deepseek-flash")
    act = actual(real_usage)
    assert abs(est.input_tokens - act.input_tokens) / act.input_tokens < 0.05

def test_tools_are_counted():
    a = estimate(msgs, tools=[], model="deepseek-flash")
    b = estimate(msgs, tools=FIVE_TOOLS, model="deepseek-flash")
    assert b.input_tokens > a.input_tokens + 500
```

**口头门（这三题就是面试题）**

1. 同样一段中文，为什么 token 数是英文的 1.5–2 倍？对成本影响多大？请用你的实测数字回答。
2. 一次 agent 对话成本 0.3 元，你想压到 0.1 元，从哪几个地方下手？（缓存 / 工具精简 / 历史压缩 / 换小模型）
3. `usage` 里的 `prompt_tokens` 包不包含 `tools` 的 token？（包含，但要自己验证一遍）

#### 常见坑

| # | 坑 | 后果 |
|---|---|---|
| 1 | 算 token 时忘了 `tools` schema | 系统性低估 20–40% |
| 2 | 用 `tiktoken` 的 `cl100k` 算 DeepSeek | 误差 10–20%，只可当量级参考 |
| 3 | 多轮对话只算最后一轮 | 严重低估 |
| 4 | 把 reasoning tokens 当免费 | 实际计费 |
| 5 | 缓存命中率没有监控 | 你以为是 90%，实际 0 |
| 6 | **流式没传 `stream_options.include_usage`** | 全程拿不到 usage，等于这周白算 |
| 7 | 把 `prompt_cache_hit_tokens` 当成「省下的 token 数」 | 它是「命中数」，计费要看单价，不是看它归零 |

---

### KP4 · 采样参数 · P2 · L3 · 1.5 h

**一句话**：这五个参数是你唯一能「调模型性格」的旋钮，但它们的真实作用和你以为的不一样。

**带着问题学**：`temperature=0` 为什么还不确定？

#### 必须掌握

| 参数 | 真实作用 | 你要记住的一句 |
|---|---|---|
| `temperature` | logits 除以 T 再 softmax；T→0 趋近 argmax | 它改的是「分布的陡峭度」，不是「随机数大小」。**DeepSeek 的 thinking 模式下完全无效** |
| `top_p` | 累积概率到 p 就截断候选集 | **DeepSeek 只在 thinking 模式生效，且夹在 0.95–1.0**；非 thinking 固定 1.0，传什么都忽略 |
| `top_k` | 只保留概率最高的 k 个 | 多数 API 不暴露，别指望 |
| `frequency_penalty` | 按**出现次数**惩罚 | 理论归理论：**DeepSeek 已废弃，传了不生效** |
| `presence_penalty` | 按**是否出现**惩罚 | 同上，**已废弃** |
| `thinking` / `reasoning_effort` | 开关思考模式，并控制思考深度（`none` / `low` / `high` / `max`，默认 `high`） | **这是 DeepSeek 上真正影响「稳不稳、贵不贵、慢不慢」的旋钮**，比 temperature 重要 |
| `stop` | **生成之后**匹配截断，不禁止生成 | 所以 stop 词之前的 token 也已经计费 |
| `max_tokens` | 硬上限，达到即 `finish_reason="length"` | 截断 ≠ 成功 |

> 🔴 **这条不改，你这周会得出一个假结论**：在 DeepSeek 上「调 temperature 没反应」不是因为 temperature 没用，而是因为 **thinking 默认为 enabled，此时 temperature 被忽略**。做采样实验必须先 `thinking: {"type": "disabled"}`。

**为什么 `temperature=0` 也不确定（必须能列 3 条）**
1. 浮点运算与并行归约顺序不固定（GPU kernel 非确定性）
2. 批处理（batch）中不同样本共享计算，切分方式影响结果
3. MoE 路由 / 分布式推理的 all-reduce 顺序
4. 有的服务端在 T=0 时仍保留极小采样概率

#### 怎么检测

**实验（条件写死，别漏）**：`thinking: {"type": "disabled"}` + `temperature=0`，同一 prompt 连跑 10 次，记录输出是否完全一致、差异在哪；**再开 thinking 跑 10 次**，对比两组差异 —— 如果只在开着 thinking 时有差异，那差异来自「思考路径」，不是来自采样。

**口头门**：如果我要「稳定但多样」，在 DeepSeek 上怎么配？（答：先关 thinking 保稳定，再靠跑 N 次挑一个来保多样；`top_p` 在非 thinking 下是固定值，调不动）

#### 产物

`sampling.md`：一张参数表 + 10 次实验结果 + 你的归因（哪几条是你能验证的，哪几条是推测）。

---

### KP5 · Context window / Lost in the Middle · P2 · L2 · 1.5 h

**一句话**：上下文不是「容量」问题，是「注意力分配」问题 —— 放在中间的会被忘掉。

**为什么只是 L2**：这周只要建立直觉 + 一个实验，W5 才是主场（预算、压缩、分层）。

#### 必须掌握

| 要能说 | 判据 |
|---|---|
| 窗口 = input + output | 不是只有 input |
| LITM 结论 | 关键信息在开头/结尾时召回高，在中间时显著下降，且**长上下文不会自动解决** |
| 对 agent 的直接启示 | ①用户约束放 system 或最后一轮 ②长工具输出必须摘要 ③不要指望「都塞进去」 |

#### 怎么检测

**实验**：needle-in-haystack，同一关键句放**开头 / 中间 / 结尾**，每处跑 5 次，记录命中率。

**口头门**：你的 agent 有 20 轮对话 + 3 个工具的大输出，用户在第一轮说「预算不超过 500 元」。这个约束你会放在哪？为什么？

#### 产物

`context.md`：一张 3 行结果表 + 3 条对 W5 的设计约束（写下来，下周直接用）。

---

### KP6 · Thinking 开关 / reasoning token 与计费 · P2 · L2 · 1.0 h

**一句话**：推理模型的「思考」是**按 token 收费但你看不见**的部分，它决定了成本和延迟的量级。

#### 必须掌握

| 要能说 | 判据 |
|---|---|
| reasoning token 计费 | 算在 `completion_tokens` 里，`usage` 里单列 `reasoning_tokens`；**它计费但你看不到内容** |
| 什么时候值 | 多步规划、数学、需要自检的任务 |
| 什么时候不值 | 简单工具调用、格式转换、分类 —— 开 thinking 是纯浪费钱和延迟 |
| 延迟特征 | 首 token 可能很晚（要先「想」），所以 TTFT 指标在开 thinking 时意义不同 |
| **怎么开** | DeepSeek 上不是换模型，是加 `thinking: {"type": "enabled"}` + `reasoning_effort` |

#### 怎么检测

**实验**：同一个任务，`thinking: disabled` 跑一次、`thinking: enabled`（`reasoning_effort: high`）跑一次，对比 `usage.reasoning_tokens` 占比、总耗时、答案质量。**基座是 `deepseek-flash`，不是两个不同模型。**

> 注意：开 thinking 时 `tool_choice` 的 `required` 和「指定某个工具」会直接 400 —— 这个坑留到 W3 会踩到，先记下来。

**产物**：一张 5 行的「任务类型 → thinking 开/关 → 理由」判断表。这张表 W6 做模型路由时直接复用。

---

### KP7 · BPE 原理（选看）· P3 · L2 · 1.0 h

**一句话**：你只需要三句话 + 一张图，不需要会写。

**为什么降级**：你一年不会手写一次 BPE。而「为什么中文贵」「为什么模型数不清字母」这两件事，HF 的一章 30 分钟就能讲明白。

#### 必须掌握（只有这些）

1. **粒度权衡**：按字符 → 序列太长；按词 → 词表爆炸 + OOV。BPE 用「高频字节对合并」在中间取平衡。
2. **为什么中文贵**：中文常用字多、字组合多，同样信息量切出来的 token 更多；且很多中文词跨 token 边界。
3. **为什么数不清字母**：`strawberry` 可能被切成 `str|aw|berry`，模型看到的是 3 个整体，不是 10 个字母。
4. **merge 的直觉**：反复把出现次数最多的相邻对合并成一个新符号，直到词表达标。**迭代次数 = 合并次数 = 词表增量。**

#### 输入（严格限时）

| 材料 | 时间 | 备注 |
|---|---|---|
| HF NLP Course 第 2 章 Tokenizers | 30 min | 图多，讲「在干什么」 |
| `minbpe/basic.py` | 20 min | 只读 60 行核心，**不要自己重写** |
| Karpathy 视频 | **只看前 30 分钟** | 看到开始写 `get_stats` 就停 |
| Sennrich 2016 §3 | 0 | 你已读过，不再花时间 |

#### 怎么检测

**口头门（三个问题，30 秒内答完）**
1. 为什么「词表越大越好」是错的？
2. 同一段话中文比英文贵，根因是什么？
3. `strawberry` 里几个 `r`？模型为什么容易答错？

**产物**：`tokenizer.md`，300 字 + 一张 3 步 merge 示意图（手画拍照也行）+ tiktoken 中英对比数字。

> **超时就砍**：如果这 2 小时用完了你还在看视频，立刻停。这部分的 KPI 是「能讲清楚」，不是「能实现」。

---

## 2.9 本周明确不做什么（写在这儿，防止提前跑偏）

| 不要做 | 为什么 | 什么时候做 |
|---|---|---|
| 文档导入 / 分块 / 检索 | 那是 W3 纵切 v0 的事；本周只造「能流式对话 + 能算钱」的底座 | W3 |
| 接 RAG 框架（LlamaIndex / LangChain） | 它会把「来源、引用、召回」的真实细节藏起来，正好是你最该自己写的那部分 | W9 之后再考虑 |
| 前端 UI / 页面 | CLI 打印就够；UI 是最吸时间、最低价值的工作 | 需要给人演示时 |
| `failures.jsonl` | 失败样本从 W3 跑通纵切才开始攒，现在没有真实失败可记 | W3 |
| 提前抽象（工厂 / 插件 / 基类） | 只有一个调用点时，抽象一定是错的；等第二个调用点出现再抽 | 出现时再抽 |

> 这周唯一必须守住的是：**`messages.py` + `sse.py` + `cost.py` 能拼起来跑一次真实对话。** 其余全是加分项，做不完不影响 W2。

---

## 3. 本周交付物清单（打勾）

```
week1/
├── messages.py              # KP1 数据类 + 校验 + 安全裁剪
├── trim_history()           # KP1 按轮次裁剪
├── sse.py                   # KP2 解析器（30–45 行）
├── splice.py                # KP2 工具参数分片拼接
├── stream_client.py         # KP2 流式 + 取消 + 超时 + TTFT
├── cost.py                  # KP3 estimate / actual / compare
├── event.py                 # 事件信封：ts / event_version / session_id / turn_id / trace_id
├── transcript.py            # ★ 汇总：messages + 事件流 双向可回放（事件带信封）
├── smoke.py                 # 端到端冒烟：真实对话 → 工具调用 → 回填 → 第二轮
├── cases/*.json             # 4 个序列场景
├── fixtures/stream_raw.txt  # 真实流（含工具调用分片）
├── test_*.py                # 全部断言
├── NOTES.md                 # role 矩阵 + finish_reason 表 + 报错原文 + TTFT
├── sampling.md              # KP4
├── context.md               # KP5
├── tokenizer.md             # KP7
└── README.md                # 200 字 × 3 模块：做了什么、怎么验、坑在哪
```

| 交付物 | 判据 |
|---|---|
| `transcript.py` | 能把「历史消息 + 一次流式响应」还原成完整消息，并 JSON 存盘 → 读回 → 逐字段相等 |
| `event.py` | **每条事件都有 5 个字段**（`ts` / `event_version` / `session_id` / `turn_id` / `trace_id`），缺一个直接 fail |
| `test_*.py` | `pytest -q` 全绿，**且每个测试失败时给出的信息能直接定位**（不要只写 `assert x`） |
| `NOTES.md` | 有真实报错原文、有 TTFT 数字、有 role 矩阵 |
| `README.md` | 别人（或者三个月后的你）不用问你就能跑起来 |

---

## 4. 周日验收

### 代码验收（4 条命令，对应门 A + 门 B）

```bash
pytest -q                          # 全绿
python -m week1.smoke              # 端到端跑通一次真实对话 + 工具调用
python -m week1.replay fixtures/stream_raw.txt   # 离线重放，事件数与线上一致
python -m week1.events --session s1              # 按 session 过滤事件，验证 5 个信封字段都在
```

### 10 道闭卷题（限时 15 分钟，不看代码）

1. 一次工具调用，`messages` 里多了几条消息？分别是什么 role？
2. 为什么 `tool` 消息必须紧跟 `assistant(tool_calls)`？顺序错了会怎样？
3. 流式下 `tool_calls` 为什么是分片的？你怎么知道哪一片属于哪个工具？
4. `arguments` 分片拼接时，用 `=` 和 `+=` 有什么区别？
5. SSE 和 chunked transfer 是什么关系？
6. 取消一个流式请求，你要做哪三步清理？漏了会怎样？
7. `temperature=0` 为什么不能保证输出确定？至少说 3 个来源。
8. 一次 agent 请求的 input token 由哪几部分组成？哪部分最容易漏算？为什么它会被重复计费？
9. 缓存命中为什么便宜？列出 3 条提高命中率的具体做法。
10. lost in the middle 对你的上下文装配有哪 3 条直接影响？

**评分**：8 题以上 → 过；6–7 → 回读对应 KP；≤5 → 重做门 A。

### 自我评分表（每项 0–2 分，满分 40）

| 维度 | 0 分 | 1 分 | 2 分 | 得分 |
|---|---|---|---|---|
| KP1 数据类 | 写不出来 | 能往返但有丢失 | 无损 + 校验能抓 4 类坏序列 | |
| KP1 判断力 | 说不清为什么 | 知道规则 | 能说出「按条数截断为什么错」 | |
| KP2 解析器 | 靠 SDK | 能跑但切断就崩 | 任意切分点都不崩 | |
| KP2 拼接 | 没做 | 单工具能拼 | 双工具交错能拼 | |
| KP2 取消 | 没做 | 能 cancel | cancel + aclose + 连接关闭验证 | |
| KP3 估算 | 没做 | 误差 > 10% | 误差 < 5% 或能解释差异 | |
| KP3 判断 | 只会念公式 | 能算单次 | 能说清「重复计费」 | |
| KP4 | 只会调参 | 能说作用 | 能解释 T=0 不确定 | |
| KP5 | 没做实验 | 有数据 | 有数据 + 3 条设计约束 | |
| KP6 | 没跑 | 跑过 | 有判断表 | |
| KP7 | 没看 | 看过 | 能 3 句讲清 | |
| 复盘质量 | 没写 | 写了 3 条 | 3 条 + 1 个真问题 | |
| 文档 | 没有 | 有 README | README 能让别人跑起来 | |
| 坑清单 | 没记 | 记了 | 记了 + 每条都有触发场景 | |
| 时间控制 | 严重超时 | 略超 | 25 h ±2 h | |
| 每日记录 | 缺 3 天以上 | 缺 1–2 天 | 7 天全有 | |
| 代码可读性 | 一坨 | 能读 | 有类型 + 有 docstring | |
| 测试有效性 | 没测 | 有测试 | 失败信息能定位 | |
| 端到端 | 跑不通 | 能跑 | 能跑 + 能重放 + 事件带 5 个信封字段 | |
| 能否讲清 | 讲不清 | 讲得磕巴 | 能 5 分钟讲给同事 | |

**≤ 28 分**：Week 2 之前补 4 小时，重点补 KP1/KP2。
**≥ 34 分**：可以提前开始 Week 2 的 Day 1。

---

## 5. 时间不够怎么砍（按顺序砍）

| 顺序 | 砍什么 | 怎么砍 | 代价 |
|---|---|---|---|
| 1 | KP7 BPE | 2 h → 0.5 h（只看 HF 那章） | 无，面试够用 |
| 2 | KP6 Reasoning | 1.5 h → 0.5 h（只跑一次看 `usage`） | 无 |
| 3 | KP5 Context | 压到 1 h（只读结论，不做实验） | W5 要补 |
| 4 | KP4 采样 | 压到 1 h（只读 HF blog） | 低 |
| 5 | **不要砍 KP1 / KP2 / KP3** | 这三个是地基 | 砍了后面四周全塌 |

**反向调整**：如果 KP1 或 KP2 严重超时（> 9 h），说明基础比预想的薄，**把 KP4–KP7 全砍掉**，用省出的 6 小时补 KP1/KP2。这周的目标是「会写」，不是「都看过」。

---

## 6. 每天收工写什么（10 分钟模板）

```markdown
## D3 周三 · 流式解析器

**今天能讲给别人听的三件事**
1. SSE 是按 "\n\n" 分帧的，不是按行；按行解析会在长事件上崩
2. `data:` 可以有多行，要用 "\n" 拼接而不是覆盖
3. TCP 会在任意字节位置切包，所以解析器必须缓冲到帧边界

**今天的疑问**
- 服务端如果一直不发字节也不断开，httpx 的 read timeout 能兜住吗？→ 明天查

**今天踩的坑**
- 忘了处理 ":" 开头的注释行，第一次回放直接抛了 JSONDecodeError
```

---

## 7. 这周的产出，后面怎么用

| 本周产物 | 谁会用 | 怎么用 |
|---|---|---|
| `messages.py` + `trim_history` | **W4** agent loop | 每一轮都在改这个列表；裁剪逻辑直接复用 |
| `transcript.py` | **W4 / W12** | W4 用它做可回放调试；W12 的 checkpoint 就是它的扩展 |
| `sse.py` | **W12** | 断线重连的事件解析基础 |
| `splice.py` | **W3** | 工具调用落地的必经之路 |
| `cost.py` | **W6 / W13** | 预算熔断和成本归集的口径来源 |
| `fixtures/stream_raw.txt` | **W2 / W11** | 离线重放测试的样本 |
| `context.md` 的 3 条约束 | **W5** | 上下文预算分配的设计输入 |
| KP6 的模型判断表 | **W6** | 模型路由的初版规则 |

> 这周所有东西都会被复用。所以**别写一次性脚本**，写成能 import 的模块 —— 这是 25 小时里最容易被浪费掉的部分。

---

## 附录 A · 10 道闭卷题答案要点

**1.** 三条：`assistant(content=null, tool_calls=[...])`、`tool(tool_call_id=..., content=...)`、以及下一轮 `assistant(content=最终回答)`。并行调 3 个工具则 `tool` 消息有 3 条。

**2.** 模型靠「声明要调什么 + 紧接着的结果」建立因果配对；`tool_call_id` 是唯一的关联键。顺序错 → 400（`tool_calls must be followed by tool messages`）或模型重复调用同一工具。

**3.** 服务端边生成边发，参数是逐字符生成的，因此按 `index` 标识归属、按到达顺序追加。首片带 `id` 和 `function.name`，后续片只有 `arguments` 片段。

**4.** `=` 会覆盖，最终只剩最后一片 → 参数永远是不完整 JSON；`+=` 才能拼出完整字符串。**必须用 `+=`。**

**5.** 正交：SSE 是内容格式（`data:` / 空行分帧），chunked 是 HTTP 传输编码（长度前缀）。SSE 一般跑在 chunked 长连接上，但两者互不依赖。

**6.** ① `task.cancel()` 停止消费 ② `await resp.aclose()` 释放连接回池 ③ 视情况 `await client.aclose()`。漏 ② → 连接泄漏，并发上升后池耗尽；注意**取消不等于服务端停止计费**。

**7.** ① GPU 浮点归约顺序非确定 ② batch 内样本切分方式影响结果 ③ MoE 路由 / 分布式 all-reduce 顺序 ④ 部分服务端 T=0 仍留极小采样概率。

**8.** `system` + `tools` schema + `history` + 本轮输入 + 输出（+ reasoning）。最容易漏 `tools`；它**每次请求都重发**，所以 5 个工具 × 3 次调用 = 3 倍计费。

**9.** 缓存的是前缀的 KV，命中后这部分按低价计费。三条做法：① system 和 tools 顺序固定不动 ② 变化内容放最后 ③ 不在前缀里插时间戳/随机 ID。

**10.** ① 用户约束放 system 或最后一轮，不放中间 ② 长工具输出必须摘要后再入上下文 ③ 不要用「塞更多」解决召回问题，要用检索/定位。

---

## 附录 B · 面试高频（本周就该能答）

| 问题 | 及格线 | 加分项 |
|---|---|---|
| 同样的中文文本，为什么 token 比英文多？对成本影响多大？ | 说出 1.5–2 倍 + 原因（字组合多、跨边界） | 给出实测数字 + 算一次真实请求的钱 |
| `temperature=0` 能保证确定吗？ | 不能 | 列出 3 个非确定性来源 |
| 流式下工具参数是分片到达的，你怎么拼？ | 按 index 累加 `arguments` | 说出 `id`/`name` 只在首片、后片为 null 的坑 |
| 用户中途关页面，正在跑的请求怎么处理？ | cancel + aclose + 记录 | 说出「取消不等于停止计费」 |
| 工具调用漏了回填会怎样？ | 400 或死循环 | 说出服务端报错原文 |
| 一次请求花了 5 块钱，怎么定位？ | 按 token 构成拆 | 说出 tools 重复计费这个隐藏项 |
