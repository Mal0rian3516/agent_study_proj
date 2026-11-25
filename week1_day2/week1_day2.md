# Week1 · Day2 · 消息协议 II：把结构写出来

> 一天一个文件。本文是**工作文档**：已知事实带出处和重要度，空白只留给我必须自己产出的东西（代码、报错原文、实测结论）。
> 计划依据：Week1 详细学习计划 D2（3.5 h）｜必须产出：`messages.py`、`cases/text.json`、`cases/one_tool.json`、`finish_reason` 表

---

## 门 0 · 开工前 5 分钟

- [x] `.venv` 激活，`python -c "import httpx, pytest, dotenv"` 能跑
- [x] `.env` 里有 `DEEPSEEK_API_KEY`，`git check-ignore -v .env` 有输出
- [x] `mkdir -p week1/cases` 建好
- [x] day1 的 B4-Q3 表在手边（Part C 直接复用）

---

## 目录（今天产出什么）

| # | 段落 | 产出 | 计划依据 | 状态 |
|---|---|---|---|---|
| A0 | 需求 | 为什么写这个文件 | — | ✅ |
| A1 | 产出清单 | 4 个文件 | 0:00–1:30 | ⬜ |
| A2 | 已知约束 | 5 条，带出处和重要度 | — | ⬜ |
| A3 | 三个决定 | 答案已定，照此实现 | — | ⬜ |
| A4 | case 来源 | 2 个真实 case | — | ⬜ |
| A5 | 验收 | `pytest -q` 绿 | 完成标志 | ⬜ |
| A6 | 自测 | 4 问 | — | ⬜ |
| **B** | 漏回填实测 | 报错原文 + 3 问 | 1:30–2:30 | ⬜ |
| **C** | finish_reason 表 | 6 种 × 动作 | 2:30–3:00 | ⬜ |
| **D** | SSE 预热 | 3 问 | 3:00–3:30 | ⬜ |
| **E** | 今日复盘 | 4 条 | 最后 10 min | ⬜ |

---

# Part A · messages.py（90 min）

## A0 · 需求（为什么写这个文件）

**背景**：现有两个脚本能跑，但每次请求都在手抄 dict —— 字段名拼错就 400；模型返回的是 SDK 对象，既不能检查也不能裁剪。

**要解决的四个问题**

| # | 问题 | 会在哪里暴露 |
|---|---|---|
| 1 | 手写 dict，字段名无保护 | 拼错即 400，报错还不告诉你该写哪个字段 |
| 2 | SDK 对象不能增减字段 | 想删历史里某几条时无从下手（W5 要用） |
| 3 | D3 的流式分片拼出「半个 Message」 | 分片要能接住对象并继续往里拼字符 |
| 4 | 后续所有操作都基于「消息列表」 | 裁剪 / 校验 / 存盘都要能遍历和修改 |

**需求一句话**：把「一条消息」「一次工具调用」变成自己可控的类型，并在它和 API JSON 之间做无损转换。

**接口契约**：在 `Week1 详细学习计划（25h · 逐知识点验收）.md` 第 253–290 行，KP1 的「骨架（照这个签名写，肉自己填）」。两个方法的不变量：

| 方法 | 输入 | 输出 | 不变量 |
|---|---|---|---|
| `from_api(d)` | 一条消息的 dict（可能带 `refusal` / `audio` 等杂字段） | `Message` | 不认识的键丢掉 |
| `to_api()` | — | 能直接放进 `messages` 的 dict | 键集最小：`role` / `content` / `tool_calls` |

**改造前后**

```python
# 现在：手抄 dict，SDK 对象直接塞回去
messages = [{"role": "user", "content": "杭州天气"}]
message = send_messages(messages)
messages.append(message)
messages.append({"role": "tool", "tool_call_id": tool.id, "content": "24℃"})

# 之后：对象 + 一行转换
msgs = [Message(role="user", content="杭州天气")]
resp = send_messages([m.to_api() for m in msgs])
msgs.append(Message.from_api(resp.model_dump()))
msgs.append(Message(role="tool", tool_call_id=tc.id, content="24℃"))
```

**为什么不能继续用 SDK 对象**

| | SDK `ChatCompletionMessage` | 自己的 `Message` |
|---|---|---|
| 字段数 | 8（5 个 API 不认） | 4 |
| 能删字段吗 | 不能 | 能 |
| 能从流式分片构造吗 | 没有这条路径 | 可先建空对象再拼 |
| 转换是否显式 | 隐式（SDK 内部 dump） | 显式（`to_api()` 可读） |

## A1 · 产出清单

- [x] `week1/messages.py` —— `ToolCall` / `Message` / `to_api()` / `from_api()`
- [x] `week1/cases/text.json`、`week1/cases/one_tool.json`
- [x] `week1/test_messages.py` —— `test_roundtrip_all_cases()`，今天只跑 2 个 case

签名照抄 Week1 计划 §KP1「骨架」段（第 253–290 行）。**今天只写前四个**：`ToolCall` / `Message` / `to_api()` / `from_api()`；`validate_sequence()` 和 `trim_history()` 是 D3 的活，今天就留空。

> **改签名 = 今天白干。** D3 的 `iter_events()` 和 W4 的 loop 都建在这几个字段上。

## A2 · 已知约束（照这个写，别自己发明）

| 项 | 结论 | 出处 | 重要度 |
|---|---|---|---|
| `ToolCall.arguments` | 必须是 `str`（JSON 字符串），不是 `dict` | 实测 2026-11-08：`arguments='{"location": "Hangzhou, Zhejiang"}'` | P0 |
| `assistant.content` | 带 `tool_calls` 时实测返回 `""`，不是 `null`；`to_api()` **原样回传，不归一化** | 实测 2026-11-08 | P0 |
| `to_api()` 输出键集 | 只输出 `role` / `content` / `tool_calls[{id,type,function{name,arguments}}]`；**不带** `index` / `refusal` / `annotations` | day1 B2.3：手工最小 dict 重发返回 200 | P0 |
| `from_api()` 未知字段 | 丢掉。`reasoning_content` / `refusal` / `audio` 存了也不会被回传 | 推断（基于上一条） | P1 |
| `content` 三态 | `None` / `""` / 有值，三态都要能表示 | 往返断言 `== raw` 要求无损 | P0 |

## A3 · 三个决定（答案已定，直接实现）

| 决定 | 结论 | 依据 |
|---|---|---|
| `arguments` 存 `str` 还是 `dict` | `str` | 流式分片到达时可能是半截 JSON（`{"city": "北`），`dict` 存不下 |
| `content` 三态怎么处理 | 原样保留，`to_api()` 不归一化 | 实测返回 `""`；归一化成 `null` 会让 `== raw` 失败 |
| 未知字段怎么办 | 丢掉 | 见 A2 第 3、4 行 |

## A4 · 两个 case 从哪来（别手写 JSON）

手敲出来的是「文档理想态」，往返测试就变成自欺。**case 必须来自真实响应。**

- `cases/text.json` —— 打一次纯文本对话，把 `choices[0].message` 和发出去的 `system` / `user` 拼成数组
- `cases/one_tool.json` —— 打一次带 `tools` 的请求，让模型真调工具

存的是**你要发回去的 messages 序列**，不是原始响应体。原始响应体另存 `cases/one_tool_resp.json`。

里面有一条是「真实的一半 + 你造的一半」：`assistant(tool_calls)` 来自真实响应，`tool` 那一条是你自己拼的（`content` 写个假天气）。今天要产出的正是这两半拼起来还能无损往返。

不要存：`id`（chatcmpl-xxx）、`usage`、`created`、`system_fingerprint`——它们不属于 `messages`，存进来往返永远不可能相等。

## A5 · 验收（三条，必须全绿）

- [x] `[m.to_api() for m in got] == raw`，两个 case 都过
- [x] `got[i].tool_calls[0].arguments` 是 `str`，`json.loads` 之后是 `dict`
- [x] raw 里 `content` 是 `""` 的地方，你的是 `""`；是 `null` 的地方，你的是 `None`

> 第三条最容易骗过自己：`None` 和 `""` 在 `assert` 里不相等。

## A6 · 自测

1. `to_api()` 为什么不输出 `index`？
2. `from_api()` 收到 `refusal: null` 时应该怎么办？为什么不能直接存进 `Message`？
3. 工具调用的参数在网络上是分片到达的，一次可能只有 `{"loc` 这几个字符。如果 `arguments` 存成 `dict`，你在第一片就会失败——为什么？
4. DeepSeek 响应里 assistant 的 `content` 是什么值？`to_api()` 会不会把 `""` 和 `null` 混成一谈？

<details>
<summary>答案</summary>

1. 它不在 API 契约里，是 SDK 对象字段。带上会让 `== raw` 失败，也可能被服务端拒绝。
2. 丢掉。`to_api()` 只发最小集，存了也不会回传，只会污染往返断言。
3. 分片是**字符串片段**（如 `{"loc`），不是合法 JSON，`dict` 接不住；而且拼接是字符追加，不是键值合并。所以先存 `str`，拼完整再 `json.loads` 一次。
4. 实测是 `""`（不是 `null`）。`str | None` 能同时表达两者；风险在于把 `""` 归一化成 `None`——写成 `d.get("content") or None` 就会吞掉空串，往返断言随之失败。

</details>

> `content` 在 schema 里是 `NULLABLE REQUIRED`：**键必须在，值可为 `null`**。「键缺失」不是要处理的状态，所以 `str | None` 够用。

---

# Part B · 故意漏回填，看真实报错（60 min）

## B1 · 造坏序列

`cases/one_tool.json` 复制一份，删掉那张 `tool` 消息，直接发给 API。

```
正常：user → assistant(tool_calls) → tool → assistant
坏：  user → assistant(tool_calls)
```

## B2 · 记录（今天真正的产出）

| 项 | 内容 | 出处 / 重要度 |
|---|---|---|
| HTTP 状态码 |  | 实测 |
| 错误类型 / `error.type` |  | 实测 |
| **报错原文**（一字不改） |  | 实测 · P0 |
| 报错里有没有 `tool_call_id` |  | 实测 |
| 猜测原因 |  | 待 D3 对照 |

## B3 · 三个追问（实测后填）

1. 服务端在哪一步发现这个错误？（解析 JSON / 校验序列 / 推理）
2. 把 `tool_call_id` 改成错的 id，报错会变吗？先猜再试。
3. `assistant` 带 2 个 `tool_calls`，只回填 1 条——够还是不够？

> 验收：线上日志出现这段报错时，5 秒内认出「漏了回填」，不用搜关键词。

---

# Part C · finish_reason 语义表（30 min）

动作列已在 day1 B4-Q3 定过，直接复用；这里只补「含义」和「见过没」。

| 取值 | 含义 | 循环动作 | 见过吗 |
|---|---|---|---|
| `stop` |  | 结束，返回 content |  |
| `tool_calls` |  | 执行工具 → 回填 → 继续 |  |
| `length` |  | 截断，非成功：重试或告知用户 |  |
| `content_filter` |  | 停，告知用户 |  |
| `insufficient_system_resource` |  | 退避重试 |  |
| `aborted` |  | 重试或告知用户 |  |

> 解析完响应第一件事就是读 `finish_reason`，不能等到用 `content` 时才发现缺东西。

---

# Part D · SSE 预热（30 min，不写代码）

读 MDN Server-sent events + DeepSeek 文档的 `stream` / `stream_options`。

1. SSE 是传输协议还是内容格式？和 HTTP chunked 什么关系？
2. `stream_options.include_usage` 为什么默认关？开了之后 `usage` 在第几个 chunk？
3. 一行 `data: {...}` 和一个 SSE 事件是一回事吗？`data: [DONE]` 是 SSE 规范还是 OpenAI 约定？

> 验收：能立刻列出 stream 里一行可能出现的 ≥4 种形态（空行 / `:` 注释 / `data:` 单行 / `data:` 多行）。

---

# Part E · 今日复盘

1. **今天哪个假设被打脸了** —— D1 的 B4 三句初答，要改哪一句？
2. **A3 的三个决定，哪个如果重来会换**：
3. **明天开工第一件事**：
4. **卡住超过 20 分钟的事**：

---

## 附录 · 今日原材料索引

| 文件 | 是什么 | 进 git |
|---|---|---|
| `week1/cases/text.json` | 纯文本一轮的 messages 序列 | 要 |
| `week1/cases/one_tool.json` | 单工具四段序列 | 要 |
| `week1/cases/one_tool_resp.json` | 原始响应体（含 `finish_reason` / `usage`） | 要，D3 fixture 基础 |
| `week1/cases/bad_seq.json` | 漏回填的坏序列 | 要，B 段证物 |

> 只落盘 JSON 响应；**流式原文必须存**——`curl -N` 抓到的字节序列一去不返，D3 的 `fixtures/stream_raw.txt` 只能靠它重放。
