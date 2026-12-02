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
| **B** | SSE 解析器 | `sse.py::parse()` | 1:00–2:40 | ⬜ |
| B1 | 接口契约 | 函数签名 + 5 条约束 | 1:00–1:10 | ⬜ |
| B2 | 已知约束 | 5 条硬事实 + 2 个坑 + 1 条文档纠错 | — | ⬜ |
| B3 | 写 `parse()` | 30–45 行 | 1:10–2:30 | ⬜ |
| B4 | 切分点穷举测试 | 每个字节切分都成立 | 2:30–2:55 | ⬜ |
| B5 | 接真实流打印 | 终端字一个个出来 | 2:55–3:30 | ⬜ |
| B6 | 自测 | 4 问 | — | ⬜ |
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
| 列1 | 列2 |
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

## B3 · 写 `parse()`

**结构建议**（顺序别换）

1. `buf = b""`，`data, event, last_id` 三个变量
2. 对每个 chunk：`buf += chunk`，然后 `while b"\n" in buf:` 切出一行
3. 按行判断：空行 → 派发；`:` 开头 → 跳过；有 `:` → field/value；无 `:` → field 名 + 空值
4. `data` 累积、`event`/`id` 记下
5. 派发时：`data` 为空不产出；`[DONE]` 时 `return`
6. 流结束后：`buf` 里可能还有最后一行，处理掉，再按 EOF 规则派发一次

**代码量级**：30–45 行。超过 60 行说明你在做 D4 的活（工具参数拼接）。

## B4 · 切分点穷举测试

```python
from pathlib import Path

from sse import parse


def test_split_at_every_byte():
    raw = Path("cases/stream_raw.txt").read_bytes()
    baseline = len(list(parse([raw])))
    assert baseline == 76                      # 77 行 data 里最后一行是 [DONE]，不产出

    for cut in range(1, len(raw)):
        got = len(list(parse([raw[:cut], raw[cut:]])))
        assert got == baseline, f"cut={cut} 得到 {got}，应为 {baseline}"
```

这段测试的真正价值：**它会在 UTF-8 多字节字符和 `[DONE]` 边界上同时压你的代码**。切点落在 `[DO` 和 `NE]` 之间、落在 😊 的 4 个字节中间，都必须不崩、不多不少。

**三份 fixture 的预期事件数**

| 文件 | `data:` 行 | 产出事件 | 备注 |
|---|---|---|---|
| `stream_raw.txt` | 77 | **76** | 最后一行 `[DONE]` |
| `stream_usage.txt` | 59 | 58 | 同上 |
| `stream_nothink.txt` | 33 | 32 | 同上 |

## B5 · 接真实流打印

```python
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common_util.llm_client import client
from sse import parse

with client.chat.completions.with_streaming_response.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "用三句话解释什么是 SSE"}],
    stream=True,
    extra_body={"thinking": {"type": "disabled"}},
) as resp:
    for ev in parse(resp.iter_bytes()):
        delta = json.loads(ev["data"])["choices"][0]["delta"]
        if delta.get("content"):
            print(delta["content"], end="", flush=True)
print()
```

`parse()` 只负责「字节 → 事件」，`json.loads` 放在外面——这是分层的：**协议层不碰业务 JSON**。D4 的 `splice()` 会插在这两者之间。

**顺手记 TTFT**：

```python
import time
t0 = time.perf_counter()
# 收到第一个非空 content 时
print(f"TTFT {time.perf_counter() - t0:.3f}s")
```

跑 5 次取中位数，写进复盘。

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

# Part C · 今日复盘

1. **今天哪个假设被打脸了**：
2. **`parse()` 写了几行？超出 45 行的话，超在哪**：
3. **TTFT 中位数（5 次）**：
4. **明天开工第一件事**（D4：`splice.py` 按 index 拼 `arguments`）：

---

## 附录 · 今天用到的资产

| 文件 | 用途 | 进 git |
|---|---|---|
| `cases/stream_raw.txt` | 切分点穷举测试的基准（77 行） | 要 |
| `cases/stream_usage.txt` | 对比 `include_usage` 行为 | 要 |
| `cases/stream_nothink.txt` | 非思考模式对照 + `[DONE]` 前最后一块无 `completion_tokens_details` | 要 |
| `cases/bad_seq.json` | `validate_sequence` 的证物 1 | 要 |
| `cases/two_tools.json` | `validate_sequence` 的证物 2 | 要 |

> **fixture 是本周最值钱的资产**。它们是你唯一能不花钱、不联网就复现问题的东西，也是 D4「事件切成两半」用例的输入。
