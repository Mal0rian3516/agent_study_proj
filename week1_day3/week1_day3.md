# Week1 · Day3 · 消息协议收尾（1.0 h）+ SSE 解析器（2.5 h）

> 一天一个文件。本文是**工作文档**：已知事实带出处和重要度，空白只留给我必须自己产出的东西。
> 计划依据：Week1 详细学习计划 D3（3.5 h）｜必须产出：`validate_sequence()`、`trim_history()`、`sse.py`、`fixtures`

---

## 门 0 · 开工前 5 分钟

- [x] D2 的 `pytest -q` 仍然全绿（9 条）
- [x] `cases/` 下有 `stream_raw.txt` / `stream_usage.txt` / `stream_nothink.txt`
- [x] 能背出 D2 Part D 的 5 条硬事实（空行分帧 / `[DONE]` 短路 / `usage` 在最后一块 / delta 双路 / 无多行 `data`）
- [x] `trim_history` / `validate_sequence` 在 `message.py` 里现在是空函数体

---

## 目录（今天产出什么）

| # | 段落 | 产出 | 计划依据 | 状态 |
|---|---|---|---|---|
| **A** | 消息协议收尾 | 两个函数 + 两个 case | 0:00–1:00 | ⬜ |
| A1 | `validate_sequence` | 4 类坏序列断言 | 0:00–0:30 | ⬜ |
| A2 | `trim_history` | 截断不切断配对 | 0:30–0:45 | ⬜ |
| A3 | 补 2 个 case | `parallel_tools` / `tool_error` | 0:45–1:00 | ⬜ |
| A4 | 自测 | 3 问 | — | ⬜ |
| **B** | SSE 解析器 | `b3_sse_parser.py::parse()` | 1:00–2:40 | ⬜ |
| B1 | 接口契约 | 函数签名 + 5 条约束 | 1:00–1:10 | ⬜ |
| B2 | 已知约束 | 5 条硬事实 + 2 个坑 + 1 条文档纠错 | — | ⬜ |
| B3 | 写 `parse()` | 30–45 行 | 1:10–2:30 | ⬜ |
| B4 | 切分点穷举测试 | 每个字节切分都成立 | 2:30–2:55 | ⬜ |
| B5 | 接真实流打印 | 终端字一个个出来 | 2:55–3:30 | ⬜ |
| B6 | 自测 | 4 问 | — | ⬜ |
| B7 | 补记：chunk / 行 / 字段 / JSON | 5 个易错模型 + 5 步流程 | — | ✅ |
| B8 | 最终版：`parse()` 复盘 | 心智模型 + 4 道自测 | — | ✅ |
| **C** | 今日复盘 | 4 条 | 最后 10 min | ⬜ |

---

# Part A · 消息协议收尾（60 min）

## A1 · `validate_sequence()`：发请求之前就抓住坏序列

**需求**：服务端会 400，但你不想靠读报错文案倒推。**在发请求之前**把坏序列拦掉，且报错要说清是**哪一类、哪个 id**。

**必须抓的 4 类**（第 3、4 类未实测，标推断）

| # | 坏序列 | 服务端对应报错 | 来源 |
|---|---|---|---|
| 1 | `tool.tool_call_id` 找不到对应的 `assistant.tool_calls[].id` | 400 `The following tool_call_ids did not have response messages: <id>` | D2 B3-Q2 实测 |
| 2 | `assistant` 有 `tool_calls`，但后面 `tool` 数量不够 | 400 `(insufficient tool messages following tool_calls message)` | D2 B3-Q3 实测 |
| 3 | `tool` 出现在声明它的 `assistant` 之前 | 同 1 或 2，取决于怎么错 | **推断，未实测** |
| 4 | `assistant` 既无 `content` 又无 `tool_calls` | 未验证 | **推断，未实测** |

**契约**：违反就 `raise ValueError`，消息里带上是第几类 + 哪个 `tool_call_id` / 第几条消息。

> 判据：拿 `cases/bad_seq.json` 和 `cases/parallel_tools.json` 去调它，必须抛；抛出来的消息不能只说「序列非法」。

## A2 · `trim_history()`：截断不能切断配对

**需求**：上下文有预算（W5 展开），历史要按轮次截断。但**按条数硬切会切断 `assistant(tool_calls)` 与 `tool` 的配对**，下一次请求直接 400。

**规则**（出自 Week1 计划第 288–289 行 docstring）
```javascript
system
user U1
assistant A1
user U2
assistant(tool_calls) C2
tool T2a
tool T2b
assistant A2
user U3
assistant A3
```

- R1 = U1, A1
- R2 = U2, C2, T2a, T2b, A2
- R3 = U3, A3

期望如下:
| 期望 | 返回 |
| --- | --- |
| keep_rounds=0 | 只有 system（没有 system 就是 []） |
| keep_rounds=1 | system + R3 |
| keep_rounds=2 | system + R2 + R3 |

| 规则 | 说明 |
|---|---|
| 按「用户回合」计数 | `keep_rounds=3` 指最近 3 轮 user 起头的对话，不是 3 条消息 |
| 保留 `system` | 如果历史里有 system，永远不裁它。99%的情况下系统提示词在index=0处 |
| 绝不切断配对 | 一轮里有 `assistant(tool_calls)` + N 条 `tool`，要么全留，要么全裁 |

**不变量**：`validate_sequence(trim_history(msgs, k))` 不抛——对所有 k 都成立。

> 判据：`test_trim_never_splits_pair` 里用 10 轮带工具调用的历史，取 k=1..10 全跑一遍。这是唯一能证明「不切断」的写法。

## A3 · 补两个 case

| case | 造什么 | 为什么值得单独一个 case |
|---|---|---|
| `parallel_tools.json` | 2 个 `tool_calls`，但 `tool` 消息的**顺序与请求相反** | 测「按 `id` 配对，不按位置」。按位置配对会张冠李戴**且不报错** |
| `tool_error.json` | 工具执行失败，`content` 写 `"Error: timeout"` | 失败也要回填。不回填，模型卡在原地重试同一个工具 |

> `tool_error` 的 `content` **必须是字符串**——`tool` 消息的 `content` 是必填 string，给 `null` 会 400。

## A4 · 自测

1. 为什么不能按「条数」截断历史？举一个会 400 的具体例子。
2. 并行工具返回顺序被打乱，你按位置配对会得到什么？会报错吗？
3. 工具执行失败了，要不要回填？`content` 写什么？

<details>
<summary>答案</summary>

1. 因为一轮对话可能包含 `assistant(tool_calls)` + N 条 `tool`。按条数切可能只留了 assistant 却切掉 tool，下一轮就是 `insufficient tool messages` 400。
2. 会把 A 的结果当成 B 的。**不会报错**——这是最隐蔽的 bug，只能靠按 `id` 配对来防。
3. 要回填，`content` 写错误文本（如 `"Error: timeout"`）。不回填 → 400；回填成 `null` → 也可能 400。

</details>

---

# Part B · SSE 解析器（150 min）

## B1 · 接口契约

```python
def parse(chunks):
    """chunks: 可迭代的 bytes（线上直接用 resp.iter_bytes()）

    产出 dict：{"event": str | None, "data": str, "id": str | None}

    必须满足：
      - 空行代表一帧结束
      - 多行 data 用 "\n" 拼接
      - ":" 开头的行忽略
      - data == "[DONE]" 时正常终止，不当成普通事件产出
      - 任意字节位置切分后喂进来，事件数不变
    """
```

**两个设计决定，先想清楚再写**

| 决定 | 选项 | 提示 |
|---|---|---|
| 输入是 `bytes` 还是 `str` | `bytes` | 线上 `resp.iter_bytes()` 给的是 bytes；离线 fixture 也是 bytes。**解码放在「整行」上做**，别在 chunk 上做 |
| 缓冲按 `\n` 还是 `\n\n` | `\n` | 按 `\n\n` 切，遇到「一个事件被切成两半」时你不知道该不该等；按 `\n` 切，状态机自然成立 |

## B2 · 已知约束

**5 条硬事实（全部来自 D2 Part D 实测）**

| # | 事实 | 数字 |
|---|---|---|
| 1 | 空行 = 帧边界，`data:` 与空行 1:1 | 77 / 77 |
| 2 | `[DONE]` 不是 JSON，必须短路 | — |
| 3 | `usage` 永远在最后一个数据块；`include_usage` 只影响前面的块有没有 `usage: null` | — |
| 4 | thinking 模式下 `delta` 有两路（`reasoning_content` / `content`） | 前 20+ 帧 `content` 是 `null` |
| 5 | 三份流里都没有多行 `data:` | 要手工造用例 |

**两个坑**

| # | 坑 | 后果 |
|---|---|---|
| 1 | **解码必须在整行上做** | `stream_nothink.txt` 里有 😊（4 字节 UTF-8）。按 chunk 解码，字符被切开 → `UnicodeDecodeError` |
| 2 | `\r\n` | DeepSeek 用 `\n`，但通用解析器切行后要 `line.rstrip(b"\r")`，否则 `data` 末尾多个 `\r`，JSON 解析失败 |

**一条文档纠错**

> 资源清单第 140 行写「不开 `include_usage` 就一帧都没有」——**实测证伪**。
> `stream_raw.txt`（没开）最后一个数据块照样带 `usage`。开关只决定**前面的块**有没有 `usage: null`。
> D5 算钱时直接用最后一块的 `usage`，不必为了拿 usage 而开 `include_usage`。

## B2.5 · 补：EOF 是什么，为什么终止条件有两个

**EOF = End Of File**，直译「文件结束」。流式场景里它表示：**上游不会再给你任何字节了**。

它不是特殊字符（没有 `\x04` 这种「EOF 字节」），也不是 `[DONE]`。它是**迭代器结束**这个状态：

```python
for chunk in resp.iter_bytes():
    ...
# 循环退出 = EOF
```

Python 内部用 `StopIteration` 表示「没有了」，`for` 循环会自己接住它，所以你看不到异常。

**两个终止条件的分工**

| | `data: [DONE]` | EOF |
|---|---|---|
| 层级 | 应用协议（OpenAI 约定） | 传输（连接/迭代器结束） |
| 有数据吗 | 有，是哨兵值 | 没有字节了 |
| 正常吗 | 正常结束 | 可能正常，也可能截断 |
| 解析器动作 | 校验后 `return` | 收尾：处理 `buf` 残余 + flush `data` |

正常流：`[DONE]` 先到，解析器 `return`，后面的 EOF 根本不影响你。
真正要处理的是 **EOF 时帧还没结束**：`buf` 里可能有一行没有 `\n`，`data` 里可能有一帧没有空行。所以 `parse()` 在 `for` 循环后还有一段收尾：

```python
if buf:      # 最后一行没有 \n
    ...
if data:     # 最后一帧没有空行
    yield {...}
```

**一句话**：`[DONE]` 是「业务说完了」，EOF 是「字节没有了」。正常流两者都有；断线/截断时可能只有 EOF。

> 规范（WHATWG）说 EOF 时丢弃未完成的帧；本项目约定尽量 flush。对现有 fixture 两者结果相同，但要在 docstring 写清楚。
> 注意：网络硬断/取消通常抛异常（`ReadError` / `CancelledError`），不是干净的 EOF，不会自动走这段收尾。

## B3 · 写 `parse()`

**结构建议**（顺序别换）

1. `buf = b""`，`data, event, last_id` 三个变量
2. 对每个 chunk：`buf += chunk`，然后 `while b"\n" in buf:` 切出一行
3. 按行判断：空行 → 派发；`:` 开头 → 跳过；有 `:` → field/value；无 `:` → field 名 + 空值
4. `data` 累积、`event`/`id` 记下
5. 派发时：`data` 为空不产出；`[DONE]` 时 `return`
6. 流结束后：`buf` 里可能还有最后一行，处理掉，再按 EOF 规则派发一次

**代码量级**：30–45 行。超过 60 行说明你在做 D4 的活（工具参数拼接）。

## B4 · 切分点穷举测试（三份 fixture）

**完整代码在 `week1_day3/b4_test_sse_parser.py`。** 这里只记验收标准，不复制实现，避免两份代码漂移。

fixture 直接用 `week1_day2/cases/` 下的三份 txt，不复制：

| 文件 | `data:` 行 | 产出事件 | 备注 |
|---|---:|---:|---|
| `stream_raw.txt` | 77 | **76** | 最后一行 `[DONE]` |
| `stream_usage.txt` | 59 | 58 | `include_usage=True` |
| `stream_nothink.txt` | 33 | 32 | thinking 关闭，含 4 字节 😊 |

**两条验收**

1. 整条流一次喂入，事件数分别等于 76 / 58 / 32；
2. 在每个字节位置切一刀，输出必须和整条流**完全一致**：

```python
baseline = list(parse([raw]))
for cut in range(1, len(raw)):
    assert list(parse([raw[:cut], raw[cut:]])) == baseline
```

运行：

```bash
pytest week1_day3/b4_test_sse_parser.py -v
```

**为什么三份都跑**：`stream_raw` 压 23KB 长流和 `[DONE]` 边界；`stream_nothink` 里有 😊（4 字节 UTF-8），只有它能压到 4 字节字符被切开的边界；`stream_usage` 验证 `include_usage` 流也能按预期产出 58 个事件。

**为什么比较整个列表**：只比 `len` 会放过“事件数对、`data` 被截断”的实现；必须 `got == baseline`。

**耗时**：三份加起来约 4–5 秒（CPython 3.10 / WSL 实测）。

## B5 · 接真实流打印

完整代码：`week1_day3/b5_stream_print.py`。直接跑：

```bash
/home/ai3060/miniconda3/envs/wildAi_py310/bin/python week1_day3/b5_stream_print.py
```

**验收**

1. 终端逐字输出，不是一次性刷出来；
2. 每次打印 TTFT；跑 5 次，末尾输出中位数；
3. 把中位数填进 Part C 第 3 题。

**TTFT 定义**：从发请求到第一个**非空 `content`**。thinking 关闭时，这个数最接近用户感知的首 token；thinking 开启时，第一个非空 `content` 会晚很多（前面全是 `reasoning_content`），两种模式的数不能直接比。

**分层**：`parse()` 只负责「字节 → 事件」，`json.loads` 和 `delta` 取值在业务层；D4 的 `splice()` 接在 JSON 之后。

**为什么要判 `choices` 为空**：开了 `stream_options={"include_usage": true}` 时，最后一个纯 usage 块可能没有 `choices`；直接取 `["choices"][0]` 会 `IndexError`。`b5_stream_print.py` 里已经用 `choices = obj.get("choices") or []` 兜住。

## B6 · 自测

1. 为什么解码要在**整行**上做，不能在 chunk 上做？
2. `parse()` 对 `stream_raw.txt` 产出几个事件？为什么不是 77？
3. 切分点落在 `data: [DO` 和 `NE]` 之间，你的代码会怎样？
4. 为什么按 `\n` 缓冲，而不是直接按 `\n\n` 切？

<details>
<summary>答案</summary>

1. 一个 UTF-8 字符可能跨 chunk（😊 是 4 字节）。按 chunk 解码会把字符切坏 → `UnicodeDecodeError`。按行解码时，一行一定是完整的字节序列。
2. 76 个。77 行 `data:` 里最后一行是 `data: [DONE]`，它是终止标记，不产出。
3. 不产出任何东西——`buf` 里只有半行，`while b"\n" in buf` 不成立，等下一个 chunk 补齐。**这正是「不产出、不崩」**。
4. 按 `\n\n` 切，遇到「一个事件被切成两半」时你无法区分「还没结束」和「格式坏了」；按 `\n` 切，逐行更新状态机，空行自然触发派发，逻辑是单向的。

</details>

---

## B7 · 补记（2026-12-13）：chunk、行、字段、JSON 的四层边界

这一节记录今天卡得最久的点。结论先放这里：

> **`chunk`、`行`、`字段`、`JSON` 是四层，各有各的边界。**  
> chunk 边界是“读了多少字节”，行边界是 `\n`，字段边界是第一个冒号，帧边界是空行，JSON 边界是 `{}`。

### B7.1 四层各管什么

| 层 | 单位 | 边界由谁定 | 规则 | 谁处理 |
|---|---|---|---|---|
| 传输 | chunk | 一次 `read()` 读到多少 | 只是字节分组，**没有格式** | httpx |
| SSE 行 | line | `\n`（或 CRLF / CR） | 行首到第一个 `:` 是字段名 | `parse()` |
| SSE 帧 | event | 空行 | 多个 `data:` 行用 `\n` 拼 | `parse()` |
| JSON | 值 | `{}` | `json.loads(data)` | 业务层 |

最容易错的一句：

> **chunk 边界不是行边界。**  
> 一行可以横跨多个 chunk；一个 chunk 也可以包含多行。

### B7.2 字段名只在“行首”

WHATWG 的字段解析算法：

> Collect the characters on the line before the first U+003A COLON character (:), and let *field* be that string.
>
> —— [WHATWG: Server-sent events](https://html.spec.whatwg.org/multipage/server-sent-events.html#event-stream-interpretation)

翻译：**对每一行，取第一个冒号之前的全部字符作为字段名。**

所以：

| 行 | 第一个冒号前 | field | value | 结果 |
|---|---|---|---|---|
| `data: {"x":1}` | `data` | data | `{"x":1}` | 追加数据 |
| `data: a: b` | `data` | data | `a: b` | 追加 `a: b`；第二个冒号是内容 |
| `x data: y` | `x data` | x data | `y` | 未知字段，忽略 |
| ` data: y`（行首空格） | ` data` | ` data` | `y` | 未知字段，忽略 |
| `x:1` | `x` | x | `1` | 未知字段，忽略 |

**“行首”不是一句额外的规则，而是“字段名从行第一个字符开始”的自然结果。**  
`data:` 出现在行中间时，它前面已经有字符，那些字符会一起进入 field，field 就不再是 `data`。

### B7.3 `data:` 的行数 ≠ 事件数

SSE 规范规定：多个 `data:` 行的值用 `\n` 连接；MDN 的措辞：

> consecutive lines that begin with `data:` ... concatenates them, inserting a newline character between each one. Trailing newlines are removed.
>
> —— [MDN: Using server-sent events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

所以：

```text
data: a
data: b
<empty line>     ← 到这里才是一个事件
```

结果是一个事件，`data = "a\nb"`，不是两个事件。

| 流 | 事件数 | data |
|---|---:|---|
| `data: a\n\n` | 1 | `a` |
| `data: a\ndata: b\n\n` | 1 | `a\nb` |
| `data: a\n\ndata: b\n\n` | 2 | `a`、`b` |
| `: comment\n\n` | 0 | — |

**事件边界只有空行。** `data:` 出现几次都不影响事件数。

### B7.4 今天讨论的几种写法，逐个对照

```python
# A. 一行，被切成两块
[b'data: {"x":1,', b'"y":2}\n\n']

# B. 两行 data
[b'data: {"x":1,\n', b'data: "y":2}\n\n']

# C. 两行 data，逗号在第二行开头
[b'data: {"x":1\n', b'data: ,"y":1}\n\n']

# D. 没有换行，却在第二块写 data:
[b'data: {"x":1', b'data: ,"y":1}\n\n']

# E. 第二行没有 data:，字段名变成 x
[b'data: {"x":1\n', b'x:1}\n\n']
```

实际解析结果：

| # | 结构 | 最终 `data` | `json.loads` |
|---|---|---|---|
| A | 1 行、2 块 | `'{"x":1,"y":2}'` | ✅ `{'x':1,'y':2}` |
| B | 2 行 data | `'{"x":1,\n"y":2}'` | ✅ `{'x':1,'y':2}` |
| C | 2 行 data | `'{"x":1\n,"y":1}'` | ✅ `{'x':1,'y':1}` |
| D | 1 行，`data:` 在行中间 | `'{"x":1data: ,"y":1}'` | ❌ JSONDecodeError |
| E | 第 2 行字段名是 `x` | `'{"x":1'` | ❌ JSONDecodeError |

A、B、C 都是合法 SSE；D、E 也是合法 SSE，只是 **data 不是合法 JSON**。

### B7.5 “合法”说的是哪一层

| 层 | D 的流合法吗 | 含义 |
|---|---|---|
| chunk 列表 | ✅ | 任意字节怎么分组都行 |
| SSE 流 | ✅ | 能按行、按字段解析，不报协议错误 |
| JSON | ❌ | `{"x":1data: ,"y":1}` 不是 JSON |

**SSE 只把 `data` 的值当成不透明文本，不检查它是不是 JSON。**  
所以“SSE 合法”和“JSON 合法”可以同时一个为真、一个为假。

### B7.6 一个判断流程（背这 5 步）

```text
1. 读字节，直到遇到 \n           → 得到一行（chunk 边界不参与）
2. 在这一行里找第一个冒号        → field / value
3. field == "data"              → 把 value 追加进 data 缓冲
4. 空行                          → 用 \n 拼接 data，派发一个事件
5. 下一层                        → json.loads(data)
```

对应五句话：

1. **chunk 是读取单位，不是格式单位**：任意切，不影响结果；
2. **行边界是 `\n`**：chunk 边界不是行边界；
3. **字段名 = 行首到第一个冒号**：行中间的 `data:` 是内容；
4. **事件边界是空行**：`data:` 行数 ≠ 事件数，多行 `data` 用 `\n` 拼；
5. **SSE 合法 ≠ JSON 合法**：`parse()` 只到帧，JSON 在下一层。

### B7.7 明天先补这三个测试

今天时间被这一块吃掉了，明天第一件事把下面三个用例加进 `b4_test_sse_parser.py`，把认知固定住：

```python
import json

import pytest


def test_one_line_split_across_chunks():
    chunks = [b'data: {"x":1,', b'"y":2}\n\n']
    ev = list(parse(chunks))
    assert len(ev) == 1
    assert ev[0]["data"] == '{"x":1,"y":2}'
    assert json.loads(ev[0]["data"]) == {"x": 1, "y": 2}


def test_multiline_data_joined_with_newline():
    chunks = [b'data: {"x":1,\n', b'data: "y":2}\n\n']
    ev = list(parse(chunks))
    assert len(ev) == 1
    assert ev[0]["data"] == '{"x":1,\n"y":2}'
    assert json.loads(ev[0]["data"]) == {"x": 1, "y": 2}


def test_data_prefix_in_the_middle_is_content():
    chunks = [b'data: {"x":1', b'data: ,"y":1}\n\n']
    ev = list(parse(chunks))
    assert len(ev) == 1
    assert ev[0]["data"] == '{"x":1data: ,"y":1}'
    with pytest.raises(json.JSONDecodeError):
        json.loads(ev[0]["data"])
```

三个用例分别锁住：**行跨 chunk、多行 data 拼接、行中间的 `data:` 是内容**。

---

## B8 · 最终版：parse 到底在做什么（2026-12-13 复盘）

> 这一节是今天讨论完之后的「压缩版」。以后如果又混了，只读这一节。

### B8.1 五步

```text
1. 攒行：buf += chunk；while 找到 \n，切出一整行
2. 空行：把 data 列表用 "\n" 拼起来，yield 一个事件
3. 注释：":" 开头，跳过
4. 字段：第一个 ":" 前是 field，后是 value（去掉一个前导空格）
5. 分派：data → append；event/id → 覆盖；其他 → 忽略
终止：[DONE] → return；EOF → 处理 buf 残余 + flush data
```

### B8.2 只有 `data` 是「累积」

| field | 动作 | 生命周期 |
|---|---|---|
| `data` | `append(value)`；空行时 `"\n".join(data)` | 一帧，派发后清空 |
| `event` | `event = value`（覆盖） | 一帧，派发后清空 |
| `id` | `last_id = value`（覆盖） | 整条流，跨帧保留 |
| `retry` | 可忽略 | — |
| 其他 | 忽略 | — |

### B8.3 四个边界

| 边界 | 由谁决定 | 作用 |
|---|---|---|
| chunk | 一次 `read()` 读到多少 | 无，纯字节分组 |
| 行 | `\n` | 切出 `field: value` |
| 帧 | 空行 | 派发事件 |
| JSON | `{}` | 下一层 `json.loads` |

### B8.4 五个容易错的心智模型

| 错误想法 | 正确 |
|---|---|
| 一个 chunk = 一行 | 一行可以跨多个 chunk；一个 chunk 可以含多行 |
| 每个 field 都往内容里累积 | 只有 `data` 累积；`event`/`id` 是覆盖；其他忽略 |
| 一个 `data:` = 一个事件 | 空行才是事件边界；`data:` 行数不影响事件数 |
| `parse()` 会校验 JSON | `parse()` 只到帧；JSON 在 `json.loads` 那一层 |
| 行中间写 `data:` 也是字段 | 字段名只在行首到第一个冒号；行中间的 `data:` 是内容 |

### B8.5 最小伪代码

```python
def parse(chunks):
    buf, data, event, last_id = b"", [], None, None

    for chunk in chunks:
        buf += chunk
        while True:
            nl = buf.find(b"\n")
            if nl < 0:
                break
            line = buf[:nl].rstrip(b"\r").decode("utf-8")
            buf = buf[nl + 1:]

            if line == "":
                if data:
                    payload = "\n".join(data)
                    data.clear()
                    ev, event = event, None
                    if payload == "[DONE]":
                        return
                    yield {"event": ev, "data": payload, "id": last_id}
                else:
                    event = None
                continue

            if line.startswith(":"):
                continue

            field, _, value = line.partition(":")
            if value.startswith(" "):
                value = value[1:]

            if field == "data":
                data.append(value)
            elif field == "event":
                event = value
            elif field == "id":
                last_id = value
    # EOF 收尾见 B3 的参考实现
```

### B8.6 怎么判断自己真的懂了

不看文档，先预测下面四段的输出，再跑代码对答案：

1. `[b'data: {"x":1,', b'"y":2}\n\n']` —— 第二块为什么不需要 `data:`？
2. `[b'data: {"x":1', b'data: ,"y":1}\n\n']` —— 为什么 `data:` 变成了内容、JSON 为什么坏？
3. `[b'data: a\n\ndata: b\n\n']` —— 为什么是 2 个事件？
4. `[b'data: a\n', b'data: b\n\n']` —— 为什么是 1 个事件，`data` 是什么？

答案分别对应：

1. 没有 `\n`，第二块是同一行的续文；
2. 没有 `\n`，`data:` 在行中间，属于 value；
3. 两个空行，两个帧；
4. 只有一个空行，两行 `data` 用 `\n` 拼成 `'a\nb'`。

四条都能不看文档答出来，才算真正掌握；否则只是「看懂」。

> 让 GPT 修代码没问题，但它给的是结果。理解发生在你能**预测输出、解释边界、写出反例**的时候——今天卡这么久，补的就是这一层。

---

# Part C · 今日复盘

1. **今天哪个假设被打脸了**：
2. **`parse()` 写了几行？超出 45 行的话，超在哪**：
3. **TTFT 中位数（5 次）**：0.262 s（2026-12-13，WSL，thinking off，TTFT-content；5 次：0.321 / 0.278 / 0.262 / 0.203 / 0.255）
4. **明天开工第一件事**（D4：`splice.py` 按 index 拼 `arguments`）：

---

## 附录 · 今天用到的资产

| 文件 | 用途 | 进 git |
|---|---|---|
| `week1_day2/cases/stream_raw.txt` | 切分点穷举测试的基准（77 行） | 要 |
| `week1_day2/cases/stream_usage.txt` | 对比 `include_usage` 行为 | 要 |
| `week1_day2/cases/stream_nothink.txt` | 非思考模式对照 + `[DONE]` 前最后一块无 `completion_tokens_details` | 要 |
| `week1_day2/cases/bad_seq.json` | `validate_sequence` 的证物 1 | 要 |
| `week1_day2/cases/two_tools.json` | `validate_sequence` 的证物 2 | 要 |

> **fixture 是本周最值钱的资产**。它们是你唯一能不花钱、不联网就复现问题的东西，也是 D4「事件切成两半」用例的输入。
