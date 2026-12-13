# Part B 补课：SSE 从字节到事件

> 这份文档只补一件事：`week1_day3.md` 的 Part B 默认你脑子里已经有「HTTP 响应体是一条会被任意切开的字节流」这个画面，但没有把它画出来。B1 的契约、B3 的骨架，都是在这个画面上写的。
>
> 读完的判据：合上文档，你能在白纸上画出 `chunk → buf → line → event` 的数据流，并说出每一步为什么必须存在。

> **一句话心智模型（2026-12-13 补）**
> 字节流 → 按 `\n` 攒完整行 → 第一个 `:` 拆 field/value → **只有 `data` 追加** → 空行 `"\n".join` 后 `yield` → `[DONE]` 短路 → EOF 收尾。
> `parse()` 不解析 JSON；JSON 在下一层。

---

## 0. 先让 chunk 现形（5 分钟）

不要先读文档。先跑这段，亲眼看 `iter_bytes()` 交给你的到底是什么：

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common_util.llm_client import client

with client.chat.completions.with_streaming_response.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "从 1 数到 5"}],
    stream=True,
    extra_body={"thinking": {"type": "disabled"}},
) as resp:
    print("status:", resp.status_code)
    print("content-type:", resp.headers.get("content-type"))
    print("transfer-encoding:", resp.headers.get("transfer-encoding"))

    for i, b in enumerate(resp.iter_bytes()):
        print(f"{i:02d} len={len(b):4d} head={b[:36]!r} tail={b[-16:]!r}")
```

你会看到类似这样的东西（**每次块的大小都不一样**，不要记数字）：

```text
status: 200
content-type: text/event-stream; charset=utf-8
transfer-encoding: chunked
00 len= 512 head=b'data: {"id":"..."' tail=b'...}\n\ndata'
01 len= 731 head=b': {"id":"..."'   tail=b'...}\n\ndata'
02 len= 268 head=b': {"id":"..."'   tail=b'...}\n\n'
```

三个观察：

1. `content-type` 是 `text/event-stream`——这就是 SSE。
2. 每次给你的块，**和 `data:` 行不对齐**。第 00 块结尾的 `data` 可能只是下一行 `data:` 的前四个字母；第 01 块开头是 `: {...`，因为 `data` 四个字母留在了上一块。
3. 块尾可能落在 JSON 中间、`[DONE]` 中间、甚至一个 UTF-8 汉字的中间。

> 不要用 `iter_lines()` 做这个实验。它已经把「行」拼好了，你恰恰看不到拼接过程。

---

## 1. 背景：为什么会有 SSE 这一层

### 1.1 普通响应 vs 流式响应

普通请求：

```text
你 ──POST──────────────────────────► 服务端
                                      │ 生成 1000 个 token
                                      │ 大约 20 秒
你 ◄────────────────────── 200 ──────┘ 一次性收到完整 JSON
```

这 20 秒里，你的程序一个字节都拿不到。用户看到的是白屏。

流式请求：

```text
你 ──POST──────────────────────────► 服务端
你 ◄── data: {...第一帧...}   0.5 s
你 ◄── data: {...第二帧...}   0.6 s
你 ◄── data: {...第三帧...}   0.7 s
...
你 ◄── data: [DONE]          20 s   连接关闭
```

服务端**不结束响应**，每生成一小段就往同一个响应体里写一次。客户端边收边处理。首字节从 20 秒变成 0.5 秒——这是流式最直接的收益；用户感知的 TTFT（time to first token）通常比首字节晚一点，见 10.3。

### 1.2 HTTP 怎么做到「分多次写」

HTTP 响应体本来就可以分多次到达。两种常见传输方式：

- **HTTP/1.1 `Transfer-Encoding: chunked`**：每一块前面是十六进制长度，格式是 `长度\r\n数据\r\n`，最后以 `0\r\n\r\n` 结束。
- **HTTP/2**：没有 chunked，用 DATA 帧。

关键点：**这两者都只保证「字节按顺序到达」，不保证「一条消息到哪结束」。** chunked 的「块」只是传输层为了表达「长度未知」而加的长度前缀，它**不是**你的业务消息。

你用的 httpx / OpenAI SDK 已经在底层把 chunked 的长度前缀去掉了。`iter_bytes()` 交给你的是**响应体字节**，每次给多少取决于 socket 读到多少、库的缓冲策略，不取决于服务端写了几帧。

### 1.3 SSE 补上「消息边界」

SSE（Server-Sent Events）是一个**内容格式**，MIME 类型 `text/event-stream`。它规定响应体是 UTF-8 文本，规则只有几条：

| 规则 | 含义 |
|---|---|
| 一行一个字段 | `field: value`，冒号后**一个**空格会被去掉 |
| 空行结束一帧 | 连续两个 `\n` 就是一条消息的边界 |
| `data:` 可重复 | 一帧里多个 `data:` 行，用 `\n` 拼起来 |
| `:` 开头是注释 | 例如 `: keep-alive`，直接跳过 |
| `event:` / `id:` / `retry:` | 可选字段；OpenAI 风格只用 `data:` |

所以一帧的最小形态就是两行：

```text
data: {"a":1}
<empty line>
```

用带转义的字节写出来是：

```python
b'data: {"a":1}\n\n'
```

**这就是全部。** 你的 `parse()` 要做的，就是把一条被任意切开的字节流，重新还原成上面这种「字段行 + 空行」的结构。

### 1.4 三种「chunk」别混

你现在的困惑，很可能来自把下面几种「chunk」当成了同一种东西：

| 说法 | 在哪一层 | 边界由谁决定 | 你会直接处理吗 |
|---|---|---|---|
| HTTP chunked 的 chunk | 传输层 | 服务端每写一次 | 不会；httpx 已去掉长度前缀 |
| `iter_bytes()` 一次产出的块 | 传输层 → 应用层 | socket / 库缓冲 | **会**；大小任意，可能只有半行 |
| SSE 的一帧（event） | 内容格式 | 空行 | **会**；`parse()` 产出 |
| `chat.completion.chunk` 对象 | JSON 业务 | 一行 `data:` 的内容 | **会**；`json.loads` 之后 |

D2 的术语表里列了三个，少了第二个。而第二个正是你写解析器时每天要面对的。

### 1.5 SSE 是内容格式，不是传输协议

这回答 KP2 的第一个问题：

- **SSE 是内容格式**：它规定响应体里的文本长什么样。
- **chunked 是传输编码**：它规定响应体在 HTTP/1.1 上怎么分块传输。
- 两者正交，可以叠加：SSE 通常就跑在 chunked 上。换成 HTTP/2，没有 chunked 了，SSE 照样成立。

和 WebSocket 的对比：

| | SSE | WebSocket |
|---|---|---|
| 方向 | 服务端 → 客户端，单向 | 双向 |
| 底层 | 普通 HTTP 响应 | HTTP Upgrade 后独立协议 |
| 消息边界 | 空行 | 帧头 |
| 浏览器 API | `EventSource`（只能 GET、不能自定义头） | `WebSocket` |
| 断线重连 | `EventSource` 自带（`Last-Event-ID`） | 自己写 |
| LLM API 为什么选它 | 输出本来就是单向的；POST + Authorization + 代理 + 日志都现成 | 能力过剩，接入复杂 |

注意：OpenAI / DeepSeek 的流式接口虽然是 SSE 格式，但浏览器里通常用 `fetch` + `ReadableStream`，不是 `EventSource`——因为要 POST、要带 `Authorization`。**格式是 SSE，消费方式不是 EventSource。** 这就是 MDN 那页看起来对不上的原因。

### 1.6 OpenAI / DeepSeek 的「SSE」是简化版

- 只有 `data:`，没有 `event:` / `id:` / `retry:`；
- 每一帧的 `data` 是一个 JSON（`chat.completion.chunk`）；
- 最后一行是 `data: [DONE]`。**`[DONE]` 不是 JSON，也不是 SSE 规范的一部分**，它是 OpenAI 约定的哨兵值。必须在这一层短路，不能丢给 `json.loads`；
- `usage` 只在最后一个数据帧里出现；
- thinking 模式下 `delta` 有两路：`reasoning_content` 和 `content`。

### 1.6.1 为什么教程里有 `event: message`，你的流里没有

先看规范：`event:` 是**可选字段**。没有 `event:` 时，事件类型默认就是 `message`。所以下面两段对浏览器是等价的：

```text
data: hello
<blank>
```

```text
event: message
data: hello
<blank>
```

`EventSource` 对两者都会触发 `onmessage`。只有显式写了别的名字才需要 `addEventListener`：

```text
event: token
data: hello
<blank>
```

这时 `onmessage` 不会触发，必须 `source.addEventListener("token", ...)`。

那为什么教程里常见 `event: message`？

| 来源 | 为什么有 `event:` |
|---|---|
| 通用 SSE 教程 | 为了演示字段和 `addEventListener`，显式写出来 |
| 某些服务端框架 / SSE 库 | 默认给事件命名（具体看库的文档） |
| Anthropic 风格 API | 大量使用命名事件：`message_start`、`content_block_delta`、`message_stop`… |
| OpenAI Assistants / Responses API | 命名事件：`thread.message.delta`、`response.output_text.delta`… |
| OpenAI Chat Completions（DeepSeek 同款） | 只有 `data:`，没有 `event:`；`[DONE]` 是 data 哨兵 |
| DevTools / 抓包 UI | 可能把默认类型显示成 `message`，即使原始字节里没有这一行 |

结论：**你的抓包没有 `event:` 是正常的，不是漏抓。** 判断以原始字节为准：`curl -N` 或 `iter_lines()` 打出来的行；浏览器 EventStream 面板可能帮你补默认类型。

对你的 `parse()`：不要假设 `event:` 一定存在。`event=None` 就按 `message` 处理；遇到 Anthropic 那种命名事件，解析器照样产出 `event` 字符串，由消费方决定怎么分支。

### 1.7 那为什么不用 SDK 直接给的对象？

可以，而且生产代码里通常就这么干。但这周要自己写一遍，有三个具体理由：

1. **D4 的工具参数拼接**：`arguments` 是分片到达的字符串，你必须看到每一帧的 fragment 才能按 `index` 拼；SDK 给你的是对象，但拼接逻辑还是你的。
2. **取消 / 超时 / TTFT / 断线续传**：这些都要在「帧」这一层做，SDK 的便利封装会挡住你。
3. **W12 的事件日志**：把事件流落盘、可重放，前提是你能拿到「帧」这个单位，而不是最终对象。

先把这一层亲手写一次，之后再用 SDK，你就知道它帮你做了什么。

### 1.8 `parse()` 只创建一次，`yield` 只是暂停

这是最容易误解的一点：**`for ev in parse(chunks)` 不是「每来一批 chunk 就调用一次 parse」**。`parse(chunks)` 只在开头调用一次，返回一个生成器对象；之后每次 `next()` 都是**恢复**同一个函数，而不是重新执行。

```python
g = parse(chunks)   # 只创建生成器，函数体一行都还没执行
ev = next(g)        # 第一次执行：跑到 yield，暂停
ev = next(g)        # 从 yield 的下一行继续：buf、data 都还在
```

`buf` / `data` / `event` / `last_id` 是生成器的局部变量，挂在生成器帧上。`yield` 暂停时，它们和「执行到第几行」一起被保存；下次 `next()` 原样恢复。`yield` 不是 `return`——`return` 结束，`yield` 只是让出。

用一个慢速 source 验证：

```python
import time
from sse_parser import parse

def source():
    yield b'data: first\n\ndata: sec'
    time.sleep(2)
    yield b'ond\n\n'

g = parse(source())
print(next(g))                       # 立刻拿到 first
print(g.gi_frame.f_locals['buf'])    # b'data: sec' —— 半个帧停在生成器里
time.sleep(0.1)
print(next(g))                       # 2 秒后拿到 second
```

输出：

```text
{'event': None, 'data': 'first', 'id': None}
b'data: sec'
{'event': None, 'data': 'second', 'id': None}
```

第一帧 yield 之后，`buf` 里还留着 `b'data: sec'`；生成器被暂停了两秒，恢复后接着拼成 `second`。**没有任何一次「重新 parse」**。

反过来，如果每批 chunk 都新建一个 `parse`：

```python
for batch in [b'data: fir', b'st\n\n']:
    print(list(parse([batch])))
# [{'event': None, 'data': 'fir', 'id': None}]   ← EOF flush 出一个假事件
# []                                             ← 'st' 不是 data 行，被丢掉
```

这才是「数据丢了」的真正原因。正确写法是**一个 parse 吃完整条流**：

```python
for ev in parse(resp.iter_bytes()):
    ...
```

`resp.iter_bytes()` 是惰性的：没有数据时，`for chunk in chunks` 这行会停在网络读上；`parse` 的栈帧和 `buf` 原地不动。5 秒后新 chunk 到了，读返回，从下一行继续。

> 消息队列的类比只对了一半：`iter_bytes()` 像队列的消费端，但 `parse` 不是「取一条消息调一次」的函数，而是「一次创建、长期存活、`next()` 推进」的状态机。它和 `for line in open(path)` 里的文件对象更像——文件对象记得读到哪了，parse 记得 `buf` 里剩什么。

---

## 2. 四层模型：`parse()` 在哪一层

```text
TCP 字节流
   │  任意切分（网络、代理、库缓冲）
   ▼
HTTP body bytes          ← resp.iter_bytes()
   │  按 \n 找行
   ▼
SSE 行 / 帧              ← parse()
   │  一帧一个 JSON
   ▼
chat.completion.chunk    ← json.loads()
   │  delta 拼接
   ▼
文本 / reasoning / tool_calls
```

| 层 | 单位 | 边界由谁定 | 你的代码 | 典型 bug |
|---|---|---|---|---|
| TCP | 字节 | 内核 / 网络 | 不碰 | — |
| HTTP body | 任意字节块 | socket 读多少 | `iter_bytes()` | 把块当行 |
| SSE | 帧 | 空行 | `parse()` | 跨块丢半行 |
| JSON | `chat.completion.chunk` | 一行 `data:` | `json.loads()` | 对 `[DONE]` 解析 |
| 业务 | delta / tool_calls | 你的拼接 | `splice()` | 按位置配对工具 |

`parse()` 只负责 **bytes → event dict**。JSON 解析放在它外面，这是分层：协议层不碰业务 JSON。D4 的 `splice()` 在 `json.loads()` 之后，消费的是 `delta`；`parse()` 这一层只保证「帧完整、顺序不变」。

---

## 3. 你手上的流到底长什么样

### 3.1 第一帧的真实字节

`week1_day2/cases/stream_raw.txt` 的前 320 字节：

```python
b'data: {"id":"4912d634-...","object":"chat.completion.chunk",'
b'"created":1795945121,"model":"deepseek-flash",...'
b'"choices":[{"index":0,"delta":{"role":"assistant",'
b'"content":null,"reasoning_content":""},...}]}\n\ndata'
```

拆开看：

```text
data: {"id":...}     ← 314 字节（"data: " 占 6 字节，JSON 占 308 字节）
\n                   ← 这一行结束
\n                   ← 空行：这一帧结束
data                 ← 下一帧的前 4 个字节
```

**一帧 = 一行 `data:` + 一个空行。** 77 个 `data:` 行就是这么来的。

### 3.2 三份 fixture 的数量关系

| 文件 | 字节数 | 总行数 | `data:` 行 | 空行 | 产出事件 |
|---|---:|---:|---:|---:|---:|
| `stream_raw.txt` | 23,066 | 154 | 77 | 77 | **76** |
| `stream_usage.txt` | 18,414 | 118 | 59 | 59 | **58** |
| `stream_nothink.txt` | 9,023 | 66 | 33 | 33 | **32** |

为什么少 1：最后一行 `data: [DONE]` 是终止标记，不产出事件。

`stream_raw.txt` 的末尾是 `[DONE]\n\n `（`[DONE]` 后面还有一个空行和一个抓取留下的空格）。这个空格不会被处理，因为解析到 `[DONE]` 就 `return` 了。

### 3.3 「任意切分」到底长什么样

对第一帧来说，下面三种切法都合法（切法 C 的 😊 来自 `stream_nothink.txt` 第 43 行；`stream_raw.txt` 里没有 emoji，但有中文）：

```text
切法 A（运气好）：
  chunk1 = b'data: {...}\n\n'         整帧
  chunk2 = b'data: {...}\n\n'         整帧

切法 B（切在行中间）：
  chunk1 = b'data: {"id":"4912'
  chunk2 = b'd634-...}\n\ndata: ...'

切法 C（切在 UTF-8 字符中间）：
  chunk1 = b'...content":"\xf0\x9f'
  chunk2 = b'\x98\x8a"}...'
```

把第一帧按 2 / 5 / 393 字节切开，第一行就横跨了 **3 个块**（这是刻意构造的切法，不是抓包看到的真实块边界；真实边界每次不同）：

```text
chunk0  len=2    b'da'
chunk1  len=5    b'ta: {'
chunk2  len=393  b'"id":"4912...'   ← 这一块里才出现第一个 \n
```

前两块拼起来只有 7 个字节 `data: {`，里面没有换行。**任何「对每个 chunk 做 splitlines」的写法，在这里都会出错。**

---

## 4. 解析器的本质：一条字节缓冲 + 一个行状态机

### 4.1 数据流

```text
chunk ──► buf（bytes，可能半行）
            │
            │  while 找到 b"\n"
            ▼
          line（str，完整一行）
            │
      ┌─────┴──────────────┐
      │                    │
   空行                  字段行
      │                    │
      ▼                    ▼
  yield event      更新 data / event / id
```

两条缓冲，各管一件事：

1. **`buf`：字节级缓冲。** 解决「一个 chunk 只有半行」。只有找到 `\n` 才切出一行，剩下的留在 `buf` 里等下一块。
2. **`data`：帧级缓冲。** 解决「一帧有多行 `data:`」。遇到空行才把 `data` 拼起来、派发。

### 4.2 四个变量

| 变量 | 类型 | 生命周期 | 作用 |
|---|---|---|---|
| `buf` | `bytes` | 跨 chunk、跨帧 | 还没凑成整行的字节 |
| `data` | `list[str]` | 一帧 | 本帧所有 `data:` 的值（多行） |
| `event` | `str \| None` | 一帧 | 本帧的 `event:` 字段 |
| `last_id` | `str \| None` | 整个流 | 最近一次 `id:`，跨帧保留 |

`last_id` 和 `event` 的生命周期不同，这是 SSE 规范里一个容易写错的点：`event` 在派发后清空，`id` 要一直保留（浏览器重连时用它发 `Last-Event-ID`）。

### 4.3 为什么按 `\n` 缓冲，而不是按 `\n\n` 切

`week1_day3.md` 里写「按 `\n\n` 切，遇到一个事件被切成两半时你不知道该不该等」——**这句话不准确**。等就完事了，按 `\n\n` 切也能写：

```python
buf += chunk
while b"\n\n" in buf:
    frame, buf = buf.split(b"\n\n", 1)
    ...
```

它的问题不是「不能等」，而是：

1. **CRLF**：如果服务端用 `\r\n`，分隔符变成 `\r\n\r\n`，你得先归一化，否则找不到；
2. **两套切分**：切出帧之后，还要把帧按 `\n` 拆成字段行，等于做两次边界判断；
3. **EOF**：最后没有空行的那一帧，要额外处理；
4. **规范对应**：SSE 规范的基本单位是「行」，空行只是「内容为空的行」。按行处理，注释、多行 `data`、无冒号字段都能落在同一个分支里。

两种写法都能通过测试。课程选按 `\n`，是因为它把「行」当成唯一的基本单位，状态最少。**这不是「另一种一定错」，是取舍。**

---

## 5. 为什么输入必须是 `bytes`、解码必须在整行上

### 5.1 UTF-8 的字节结构

| 字节数 | 模式 | 例子 |
|---|---|---|
| 1 | `0xxxxxxx` | `A` = `41` |
| 2 | `110xxxxx 10xxxxxx` | `é` = `C3 A9` |
| 3 | `1110xxxx 10xxxxxx 10xxxxxx` | `中` = `E4 B8 AD` |
| 4 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` | `😊` = `F0 9F 98 8A` |

关键事实：**UTF-8 的续字节永远是 `0x80–0xBF`，而换行符 `\n` 是 `0x0A`。** 所以 `0x0A` 绝不可能出现在一个多字节字符的内部。换句话说：

> 以 `\n` 结尾的一行，一定落在完整的字符边界上。

这就是「按 `\n` 切字节、再对整行 decode」成立的根本原因。

### 5.2 切在 emoji 中间会发生什么

`stream_nothink.txt` 第 43 行有一个 😊，字节偏移 6032。如果在 6034 处切开：

```python
chunk1 = b'...content":"\xf0\x9f'
chunk2 = b'\x98\x8a"}...'

chunk1.decode()   # UnicodeDecodeError: unexpected end of data
chunk2.decode()   # UnicodeDecodeError: invalid start byte
```

用 `errors="replace"` 不会抛，但会把 😊 变成 `�`（切开的两边各产生替换符），**静默损坏文本**——比抛异常更糟。

### 5.3 两种正确做法

**做法 A（课程采用）：字节缓冲到 `\n`，整行 decode。**

```python
line = raw_line.rstrip(b"\r").decode("utf-8")
```

**做法 B：增量解码器。**

```python
import codecs

decoder = codecs.getincrementaldecoder("utf-8")()
text = decoder.decode(chunk)   # 内部会留住不完整的字符
```

做法 B 也正确，但之后要在 `str` 上找 `\n`，`\r` 的处理也要挪到 decode 之后。对你现在这个 30–45 行的解析器，做法 A 更直接。

> 顺带回答「为什么输入是 bytes 不是 str」：`iter_bytes()` 给的就是 bytes，`Path.read_bytes()` 读的也是 bytes。如果一上来就 `str`，你必须在某个地方处理「字符被切断」，而这个「某个地方」最好就是整行。

---

## 6. 骨架逐行翻译

`week1_day3.md` B3 的六步，对应到代码是这样：

| B3 步骤 | 代码 | 为什么 |
|---|---|---|
| 1. `buf = b""`，四个变量 | 循环外的四个赋值 | 状态要跨 chunk 存活 |
| 2. `buf += chunk`，`while b"\n" in buf` 切行 | `buf.find(b"\n")` | 只处理完整行，半行留在 `buf` |
| 3. 空行派发；`:` 跳过；有 `:` 拆字段；无 `:` 空值 | `if line == ""` / `startswith(":")` / `partition(":")` | 四种行形态，一个分支一种 |
| 4. `data` 累积，`event`/`id` 记下 | `data.append` / `event = value` | 一帧可能多行 `data` |
| 5. 派发：空 data 不产出；`[DONE]` 返回 | `if data:` / `payload == "[DONE]"` | `[DONE]` 不是 JSON，必须短路 |
| 6. 流结束处理残余行，再派发一次 | 循环后的 EOF 块 | 最后一行可能没有 `\n` |

参考实现（约 50 行，含注释和 EOF 处理）：

```python
def parse(chunks):
    """chunks: 可迭代的 bytes；产出 {"event", "data", "id"}。"""
    buf = b""          # 还没凑成整行的字节
    data = []          # 本帧的 data 值（可能多行）
    event = None       # 本帧的 event 字段
    last_id = None     # 最近一次 id；跨帧保留

    for chunk in chunks:
        buf += chunk
        while True:
            nl = buf.find(b"\n")
            if nl < 0:
                break
            raw, buf = buf[:nl], buf[nl + 1:]
            line = raw.rstrip(b"\r").decode("utf-8")

            if line == "":                    # 空行 = 一帧结束
                if data:
                    payload = "\n".join(data)
                    data.clear()
                    ev, event = event, None
                    if payload == "[DONE]":
                        return                # 生成器里 return = 停止迭代
                    yield {"event": ev, "data": payload, "id": last_id}
                else:
                    event = None              # 只有注释/空帧：清掉 event 缓冲
                continue

            if line.startswith(":"):          # 注释 / 心跳
                continue

            field, _, value = line.partition(":")
            if value.startswith(" "):         # 规范：冒号后只去掉一个空格
                value = value[1:]

            if field == "data":
                data.append(value)
            elif field == "event":
                event = value
            elif field == "id":
                last_id = value
            # retry 等其他字段按规范忽略

    # EOF：最后一行可能没有 \n。规范说丢弃未完成帧；
    # 本项目约定尽量 flush（对现有 fixture 两者结果相同）。
    if buf:
        line = buf.rstrip(b"\r").decode("utf-8")
        field, _, value = line.partition(":")
        if value.startswith(" "):
            value = value[1:]
        if field == "data":
            data.append(value)
        elif field == "event":
            event = value
        elif field == "id":
            last_id = value

    if data:
        payload = "\n".join(data)
        if payload == "[DONE]":
            return
        yield {"event": event, "data": payload, "id": last_id}
```

几个容易写错的细节：

- **用 `partition(":")`，不要用 `split(":")`。** JSON 里全是冒号，`split` 会把一行切成几十段；`partition` 只切第一个。
- **只去掉一个空格。** `data:  x` 的值是 `" x"`（前面还有一个空格），不是 `"x"`。这是规范，虽然实际 API 只发一个空格。
- **`if data:` 判断的是「这一帧有没有出现过 `data:` 行」，不是「payload 是否为空」。** `data:`（空值）会产出一个 `data=""` 的事件；只有整帧没有 `data:` 行（例如只有 `: keep-alive`）才不产出。两者语义不同。
- **`event` 清空，`last_id` 不清。** 前者是「本帧的事件类型」，后者是「整个流最近一次 id」。因此事件里的 `id` 是「最近一次 id」，本帧没有 `id:` 时沿用上一帧的值。
- **`event` 缺省值。** 规范里没有 `event:` 字段时，事件类型默认是 `message`；本项目的契约用 `None` 表示，消费方按 `message` 处理即可。
- **`[DONE]` 必须在 `yield` 之前判断。** 否则 `json.loads` 会在下游炸掉。
- **生成器里 `return` 不会报错**，它只是让迭代结束。`list(parse(...))` 会正常拿到 `[DONE]` 之前的全部事件。
- **`buf += chunk` 是 O(n²) 的**，但 LLM 流通常几十 KB，没问题；真要处理大文件，用 `bytearray` 或增量处理。
- **EOF 可以少写一段。** 如果不想在循环后重复一遍行解析，可以 `from itertools import chain`，把 `for chunk in chunks:` 改成 `for chunk in chain(chunks, [b"\n\n"]):`——在流末尾注入两个换行：第一个补完最后一行，第二个触发空行派发。代码少 10 行，但「EOF 注入」这件事要写进注释，否则别人看不懂。

---

## 7. 拿真实 fixture 跑一遍

### 7.1 故意切得很碎

取 `stream_raw.txt`，切成这样：

```text
chunk0 = raw[0:2]        b'da'
chunk1 = raw[2:7]        b'ta: {'
chunk2 = raw[7:400]      b'"id":"4912...'（393 字节）
chunk3 = raw[400:900]    （500 字节）
chunk4 = raw[900:1000]   （100 字节）
```

逐步跟踪：

| 步 | 来自 | 取出的行 | 处理 | 状态 / 产出 |
|---|---|---|---|---|
| — | chunk0+1 | 无（`buf = b'data: {'`，没有 `\n`） | 等下一块 | `buf` 7 字节 |
| L01 | chunk2 | `data: {"id":"4912...}`（314 字节） | `field=data` | `data = [308 字符]` |
| L02 | chunk2 | 空行 | 派发 | `yield` 第 1 个事件 |
| L03 | chunk3 | `data: {"id":"4912...}`（297 字节） | `field=data` | `data = [291 字符]` |
| L04 | chunk3 | 空行 | 派发 | `yield` 第 2 个事件 |
| L05 | chunk4 | 第 3 帧的 `data:` 行 | `field=data` | 继续 |
| L06 | chunk4 | 空行 | 派发 | `yield` 第 3 个事件 |

注意 L01：这一行横跨 chunk0、chunk1、chunk2 三块。`buf` 在前两块之后只有 7 字节，`while` 一次都没进；第三块到了才凑够一个 `\n`。

### 7.2 `[DONE]` 的三种切法

`[DONE]` 在字节偏移 23057 处。下面三种切法都必须正常停止：

```text
切在 [D|ONE]：  b'...data: [D' | b'ONE]\n\n'
切在 [DO|NE]：  b'...data: [DO' | b'NE]\n\n '
切在 ] 后：     b'...data: [DONE]' | b'\n\n '
```

前两种里，`buf` 里只有半行，不会产出任何事件，等下一块补齐；第三种里，空行触发派发，`payload == "[DONE]"`，`return`。**三种都不崩、不多不少。**

### 7.3 你可以自己验的数

```python
from pathlib import Path
from sse import parse

for name, want in [("stream_raw.txt", 76),
                   ("stream_usage.txt", 58),
                   ("stream_nothink.txt", 32)]:
    raw = Path("../week1_day2/cases", name).read_bytes()
    assert len(list(parse([raw]))) == want
```

### 7.4 EOF：流的终点不是字符

EOF = **End Of File**，直译「文件结束」。在流式响应里，它的意思是：**上游不会再给你任何字节了**。

它不是某个特殊字符。没有 `\x04`、没有 `[EOF]` 标记，你也不会在 `buf` 里读到它。它是**迭代器结束**这个状态：

```python
for chunk in resp.iter_bytes():
    ...
# 循环退出，就是 EOF
```

Python 的迭代器用 `StopIteration` 表示「没有了」。`for` 循环会自己接住这个异常并退出，所以你看不到它：

```python
it = iter([b"a", b"b"])
next(it)   # b'a'
next(it)   # b'b'
next(it)   # 抛 StopIteration —— 这就是 EOF
```

#### `[DONE]` 和 EOF 是两回事

| | `data: [DONE]` | EOF |
|---|---|---|
| 层级 | 应用协议（OpenAI 约定） | 传输（连接/迭代器结束） |
| 形式 | 流里的一个字节序列 | 没有字节了 |
| 有数据吗 | 有，是哨兵值 | 没有 |
| 谁触发 | 服务端主动写 | 服务端关闭 / 迭代器耗尽 |
| 正常吗 | 正常结束 | 可能正常，也可能是截断 |
| 解析器动作 | 校验后 `return` | 收尾：处理 `buf` 残余，flush `data` |

一条正常流通常是这样结束的：

```text
... data: {...} \n\n
data: [DONE] \n\n      ← 解析器在这里 return
EOF                    ← 连接关闭；解析器已经停了，不会走到这里
```

也就是说：**`[DONE]` 先到，EOF 后到**。如果 `[DONE]` 正常出现，EOF 对解析器没有影响。

EOF 真正重要的是另外两种情况：

| 情况 | 流的样子 | 解析器看到什么 |
|---|---|---|
| 服务端直接关连接，没发 `[DONE]` | 最后一个 `data:` 行 + 空行，然后结束 | `for` 循环正常退出，`buf` 为空 |
| 连接在帧中间断掉 | 最后一行没有 `\n`，或最后一帧没有空行 | `for` 循环退出，`buf` / `data` 里有残余 |
| 网络硬断 / 取消 | 抛 `ReadError` / `CancelledError` | **不是 EOF**，是异常；除非你 `try/except`，否则不会走收尾代码 |

这就是为什么 `parse()` 在 `for` 循环之后还有一段：

```python
# 1. buf 里可能还有最后一行（没有 \n）
if buf:
    line = buf.rstrip(b"\r").decode("utf-8")
    ...

# 2. data 里可能还有最后一帧（没有空行）
if data:
    payload = "\n".join(data)
    if payload == "[DONE]":
        return
    yield {"event": event, "data": payload, "id": last_id}
```

#### 规范说丢弃，本项目说 flush

WHATWG 规范：EOF 时「any pending data must be discarded」，即没等到空行的帧丢掉。
本项目的约定：尽量 flush，已经收到的 `data` 吐出去。

两种都能工作，区别在**半帧**：

- **discard**：静默丢帧，不会把坏数据交给下游，但你不知道少了一帧；
- **flush**：把不完整数据交给下游，`json.loads` 可能抛错，但至少暴露了问题。

对现有 fixture 两者结果相同（都在 `[DONE]` 前有完整空行）。选一个，写进 docstring，并用测试固定住。

#### 怎么在测试里制造 EOF

不需要特殊字节，**让 chunks 列表结束**就是 EOF：

```python
list(parse([b'data: x']))        # EOF 时 buf 里还有 "data: x"，flush 出一个事件
list(parse([b'data: x\n']))      # 行完整但没有空行，EOF flush
list(parse([b'data: x\n\n']))    # 正常空行派发，EOF 时什么都没剩
```

三行分别是三种 EOF 状态：**半行、整行没空行、完整帧**。

---

## 8. 为什么测试是「每个字节切一刀」

```python
def test_split_at_every_byte():
    # fixture 路径按你的目录结构改；现在流文件在 week1_day2/cases/
    raw = Path("cases/stream_raw.txt").read_bytes()
    baseline = list(parse([raw]))
    assert len(baseline) == 76

    for cut in range(1, len(raw)):
        got = list(parse([raw[:cut], raw[cut:]]))
        assert got == baseline, f"cut={cut} 输出不一致"
```

> **为什么比较整个列表，而不是只比 `len`：** 一个「对每个 chunk 单独 `splitlines()`」的错实现，在切点落在一行中间时仍可能产出**数量正确**的事件，但 `data` 被截断（`'{"x"'` 而不是 `'{"x":1}'`）。只比数量会放过它。B1 的不变量应该写成「输出序列完全相同」，而不是「事件数不变」。

这段测试的价值：

- **它穷举了唯一的输入维度**：切点位置。协议解析器的 bug 几乎都出在「边界落在哪」。
- 23,066 字节 → 23,065 个切点；CPython 3.10 上跑完约 **2.3 秒**，很便宜。
- 它会同时压到：UTF-8 多字节字符（`stream_raw` 里有 6 个中文，每个 3 字节）、`[DONE]` 边界、JSON 中间、空行中间。要专门压 4 字节 emoji，用 `stream_nothink` 的 😊 再跑一遍同样的循环。

它能抓到：

- `buf` 没清干净 → 某些切点事件数变多/变少；
- 只在 chunk 开头判断 `[DONE]` → 切在 `[DO|NE]` 时漏掉；
- 按 chunk 解码 → 切在中文或 😊 中间时 `UnicodeDecodeError`；
- 用 `splitlines()` 处理每个 chunk → 半行被丢掉，`data` 被截断（只比数量抓不到，比整个列表才抓得到）；
- 状态在事件之间泄漏 → 某些切点事件数变化（`event` / `id` 的值要用单独用例断言，这个测试只看数量）。

它**抓不到**：CRLF、多行 `data`、注释行、没有结尾空行的流、`[DONE]` 之后还有字节。这些要单独写小用例：

```python
def test_crlf_and_multiline_data():
    raw = b"event: greeting\r\ndata: he\r\ndata: llo\r\nid: 7\r\n\r\n"
    ev = list(parse([raw]))[0]
    assert ev == {"event": "greeting", "data": "he\nllo", "id": "7"}

def test_comment_frame_does_not_emit():
    assert list(parse([b": keep-alive\n\ndata: x\n\n"]))[0]["data"] == "x"

def test_done_stops_immediately():
    raw = b"data: [DONE]\n\ndata: never\n\n"
    assert list(parse([raw])) == []
```

---

## 9. 八个坑，一张表

| 坑 | 症状 | 写法 |
|---|---|---|
| `\r\n` | `data` 末尾多一个 `\r`，`json.loads` 报 `Expecting value` | 切行后 `raw.rstrip(b"\r")` |
| 多行 `data:` | 只取最后一行，JSON 缺半边 | `data` 用 list 累积，空行时 `"\n".join` |
| 注释行 | `: keep-alive` 被当字段 | 行首 `:` 直接 `continue` |
| 空 `data:` 行 | 误以为无事件，或误以为 `[DONE]` | 只有「整帧没有 data 行」才不产出 |
| EOF 没有空行 | 最后一帧丢失 | 约定 flush；规范说 discard，docstring 写清楚 |
| `[DONE]` 后还有字节 | 继续解析，下游 `json.loads` 崩溃 | 命中即 `return` |
| 按 chunk 解码 | 中文/emoji 被切断，`UnicodeDecodeError` | 整行解码，或增量解码器 |
| `split(":")` | JSON 里的冒号把行切碎 | `partition(":")` |

> 规范还允许用单独的 `\r` 作为换行，并要求忽略流开头的 BOM。真实 DeepSeek / OpenAI 流都用 `\n`、不带 BOM，本实现不处理这两种情况，知道有这回事即可。

---

## 10. 和 D4 / D5 的接口

### 10.1 工具参数为什么是分片的

模型是一个 token 一个 token 生成的，服务端也一帧一帧发。工具调用的 `arguments` 是一个 JSON **字符串**，所以它会被拆成多帧：

```json
{"delta":{"tool_calls":[{"index":0,"id":"call_x","function":{"name":"get_weather","arguments":"{\"ci"}}]}}
{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"ty\":\"SF\"}"}}]}}
```

- `index` 告诉你这是第几个工具调用；
- `id` 通常只在第一帧出现；
- `arguments` 要按 `index` 累加，最后 `json.loads`；
- 两个工具可以交错到达，**按位置配对会张冠李戴，而且不会报错**。

所以 `parse()` 必须**保序、不合并帧**。D4 的 `splice()` 就是在这个前提下按 `index` 拼字符串。

### 10.2 `usage` 在哪

只在最后一个数据帧。如果你在收到 `usage` 之前取消，就拿不到精确账；D5 只能估算。`[DONE]` 本身不带 `usage`。

### 10.3 TTFT 有三个定义，记清楚你测的是哪个

以 `stream_raw.txt`（thinking 开）为例：

| 指标 | 含义 | 在这份流里 |
|---|---|---|
| TTFB | 第一个字节 / 第一帧到达 | 第 1 帧（`role` 帧，没有 token） |
| TTFT-reasoning | 第一个非空 `reasoning_content` | 第 2 帧 |
| TTFT-content | 第一个非空 `content` | 第 66 帧（共 76 帧） |

B5 里的代码判断的是 `delta.get("content")`，所以它测的是 **TTFT-content**。thinking 开着的时候，这个数会把 64 帧思考时间全算进去——不是「模型没反应」，是「内容还没开始」。写复盘时把定义带上，否则数字没法比较。

---

## 11. 自测（先答，再看答案）

1. 为什么解码必须在整行上做，不能在 chunk 上做？
2. `parse()` 对 `stream_raw.txt` 产出几个事件？为什么不是 77？
3. 切点落在 `data: [DO` 和 `NE]` 之间，你的代码会怎样？
4. 为什么按 `\n` 缓冲，而不是直接按 `\n\n` 切？两种写法各自的代价是什么？
5. 一帧里只有 `: keep-alive`，会产出事件吗？一帧里是 `data:`（空值）呢？
6. `event` 和 `id` 的生命周期有什么不同？

<details>
<summary>答案</summary>

1. 一个 UTF-8 字符可能跨 chunk（😊 是 4 字节）。按 chunk 解码会把字符切坏：严格模式抛 `UnicodeDecodeError`，`errors="replace"` 则静默损坏。按行解码时，`\n`（`0x0A`）不可能出现在多字节字符内部，所以一行一定是完整的字符边界。
2. 76 个。77 行 `data:` 里最后一行是 `[DONE]`，它是终止标记，不产出事件。
3. 不产出、不崩溃。`buf` 里只有半行，`while` 找不到 `\n`，等下一块补齐；补齐后正常派发。
4. 两种都能写。按 `\n\n` 更短，但要额外处理 CRLF、帧内再拆行、EOF 没有空行；按 `\n` 状态更多，但注释、多行 `data`、无冒号字段都落在同一个行分支里，和规范逐条对应。课程选后者是取舍，不是前者一定错。
5. 只有注释：不产出（没有 `data` 行）。`data:` 空值：产出一个 `data=""` 的事件（`data` 缓冲里有一行，只是内容为空）。
6. `event` 是「本帧的事件类型」，派发后清空；`id` 是「整个流最近一次 id」，跨帧保留，浏览器重连时用。

</details>

---

## 12. 下一步

1. 跑第 0 节那段 `iter_bytes()` 实验，看一眼真实的块边界。
2. 照第 6 节自己写一遍 `sse.py`，**不要复制**；写完再对照。
3. 把 fixture 路径接对：现在流文件在 `week1_day2/cases/`，`sse.py` 在 `week1_day3/`，测试里用 `ROOT / "week1_day2" / "cases"`，或者把三份 fixture 复制到 `week1_day3/cases/`。
4. 跑 B4 的每个字节切分测试；再补第 8 节的三个小用例。
5. 跑 B5 的真实流，把 TTFT 的三个定义分开记。

> 如果还有卡住的地方，把 `parse()` 跑到某个 cut 的具体输出贴出来——有了具体字节，问题通常几分钟就能定位。

---

> 第 13、14 节的补记与最终复盘已移到 `week1_day3.md` 的 B7、B8 节，避免两份文档重复维护。
