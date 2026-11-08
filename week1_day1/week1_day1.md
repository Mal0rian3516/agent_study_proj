# Week1 · Day1 · 先看地图（2.0 h）+ 消息协议 I（1.5 h）

> **一天一个文件**：`week1_day1.md` … `week1_day7.md`。当天所有输出都进这一个文件，不再单独建 `NOTES.md` / `agent-map.md`。
> 本文是**产物**，不是读书笔记 —— 原文不复述，只放：判据 · 我的落点 · 我改掉的错 · 可自测的题。
> 原文：<https://www.anthropic.com/research/building-effective-agents>
> 原文：<https://api-docs.deepseek.com/zh-cn/api/create-chat-completion>
> 原文：<https://api-docs.deepseek.com/zh-cn/guides/tool_calls>

---

## 目录（今天产出什么）

| # | 段落 | 产出 | 计划依据 | 状态 |
|---|---|---|---|---|
| **A** | **KP0 · agent 系统地图** | 图 + 5 种模式 × 落点表 + 错题本 + 自测 | 0:00–2:00 | ✅ |
| A0 | 30 秒版 | 三句话 | — | ✅ |
| A1 | 分界线 | workflow vs agent 的一句话判据 + 图 | 口头门 2 | ✅ |
| A2 | 五种模式对照 | 信号 → 指纹 → 坑 的一张表 | 必须掌握 | ✅ |
| A3 | 选型顺序 | 3 问决策流 | — | ✅ |
| A4 | 落点 | 这 5 种各在哪周用一次 | 完成标志 | ✅ |
| A5 | 错题本 | 3 条改掉的错误认知 | — | ✅ |
| A6 | 闭卷自测 | 10 题（答案折叠） | 口头门 3 | ✅ |
| A7 | 待验证 | 5 条 checkbox，W4/W11 销账 | — | ✅ |
| **B** | **KP1 · 消息协议 I** | 矩阵 + 初答 | 2:00–3:30 | ✅ |
| B1 | 模型清单 | 能力（`/models`）+ 价格（定价页）+ 我的判断 | 开工准备 | ✅ |
| B2 | role × 字段矩阵 | **4 行 3 列** | 2:00–3:10 |✅ |
| B3 | Tool Calls | 3 行 | 2:00–3:10 | ✅ |
| B4 | KP1 三个问题的初答 | 三句话（**允许错，D2 推翻**） | 3:10–3:30 | ✅ |
| **C** | 今日复盘 | 3 条 | 最后 10 min | ✅ |
---

# Part A · KP0 agent 系统地图 ✅

## A0 · 30 秒版（先记这三句）

1. **分界线**：谁决定下一步 —— **代码决定 = workflow，模型决定 = agent**。
2. **5 种模式的判据**：**运行前能不能画出完整 DAG**。能 → 1/2/3/5；画不出节点数 → 4（orchestrator）；连下一步都要边做边定 → agent。
3. **一条原则**：先用最简单的方案，**只有复杂度能证明带来收益时才加**。复杂度的对价是延迟和成本，不是白送的准确性。

---

## A1 · 分界线：workflow vs agent

| | Workflow | Agent |
|---|---|---|
| 控制流 | 预定义代码路径，运行前能画出完整 DAG | LLM 在运行时自己决定下一步 / 用哪个工具 |
| 靠什么纠错 | 代码里的 gate / 重试 / 校验 | 每一步从环境拿 **ground truth**（工具返回、代码执行） |
| 对价 | 可预测、好调试，但不灵活 | 灵活，但成本高、错误会累积 |
| 前提 | 任务路径能事先说清 | 必须有工具 + 能信任模型的决策 |

> 原文 agent 定义里有个词别丢：**maintaining control over how they accomplish tasks**。
> 控制的是「**怎么完成**」，不是「完成什么」。分界线就落在这个 how 上 —— 丢了 how，「整体自主」就变成一句没法判的话。

### 图

```mermaid
flowchart TD
    T([任务进来]) --> Q{下一步 / 分支数<br/>由谁决定？}

    Q -->|代码，运行前定好| WF[Workflow]
    Q -->|模型，运行时决定| AG[Agent<br/>LLM 在循环里自选工具]

    WF --> C1["1. Prompt chaining<br/>固定串行 + gate"]
    WF --> C2["2. Routing<br/>分类 → 走 1 条"]
    WF --> C3["3. Parallelization<br/>固定 N 条并发 → 代码汇总"]
    WF --> C4["4. Orchestrator-workers<br/>LLM 现拆 → worker → LLM 综合"]
    WF --> C5["5. Evaluator-optimizer<br/>生成 ↔ 评分 循环"]

    C4 -.->|唯一越界的模型决策：拆几条| AG
```

那条虚线是这张图唯一的信息量：**orchestrator 是五者里唯一一只脚踩在边界上的**，因为它内部藏了一个「拆几条」的模型决策。这也是它最容易「为复杂而复杂」的原因。

---

## A2 · 五种模式：只记「什么信号 → 用什么 → 长什么样 → 会怎么错」

| 模式 | 我看到什么信号才用它 | 代码指纹 | 调用数 | 主要坑 |
|---|---|---|---|---|
| **Prompt chaining** | 步骤固定、能说清「第一步做什么第二步做什么」；每步都想要更高质量，愿意多花时间 | `a=llm(p1); b=llm(p2,a)` | N（固定） | 前一步错了后面全错；gate 太松放过错、太紧卡死 |
| **Routing** | 输入天然分成几个互斥类别，每类都该有专属 prompt / 模型；或一个 prompt 里两拨要求互相打架 | `if/elif` | 1~2 | 分错类；长尾掉进 else；类别表覆盖不全 |
| **Parallelization** | 子任务清单现在就能写死；要提速，或多视角 / 多票提置信 | `for x in [常量列表]` | N（固定） | 聚合逻辑（阈值、拼接顺序）；切分重叠导致重复劳动 |
| **Orchestrator-workers** | 子任务的数量和内容取决于输入，写代码时列不出来 | `for t in llm(P_PLAN, q)` | 2 + N | 拆错被下游放大；成本随输入爆炸；综合步骤把子任务错误盖住 |
| **Evaluator-optimizer** | 有明确且能说出口的「更好」标准；同一份输出再改一轮确实会变好 | `while not ok: out,ok=gen(),eval(out)` | 2 × 轮数 | 标准模糊 → 来回震荡；没有停机条件 |

**两个只有敲过代码才会注意的点**

- Routing 是 1~2 次调用：分类器可以**不是 LLM**（正则 / 传统分类器）→ 1 次；用 LLM 判类 → 2 次。它是五种里唯一可能**零个「LLM 做规划」**的模式。
- Orchestrator 的 N 是**输入的函数**，可能只拆出 1 个。所以「多个」不是判据，「**谁定的**」才是。

---

## A3 · 选型：按序问，命中即停

1. **一次输入，要执行几次「真正干活」的调用？**
   - 一次，但得先看它属于哪类 → **Routing**
2. **要执行多次，这份清单写代码时能列全吗？**
   - 能，且要串行 → **Prompt chaining**
   - 能，且可并行 → **Parallelization**
   - 不能，取决于输入 → **Orchestrator-workers**
3. **连「有没有下一次」都要看中间结果？**
   - 是 → **Agent**（已离开 workflow）

> 这 5 种**可嵌套组合**，orchestrator 内部常嵌 routing 或 parallelization，所以看架构图会重叠。
> 判据永远用「谁在运行时画 DAG」，不用「图长得像不像」。

---

## A4 · 我的落点：这 5 种各在哪周用一次

| 模式 | 落地点 | 用法定性 |
|---|---|---|
| Prompt chaining | **W2** 的「抽取 → 校验 → 修复」 | 真写代码（第一版主力） |
| Routing | **W6** 的模型路由（reasoning 开/关；易题 → 便宜模型，难题 → 贵模型） | 真写代码（第一版主力） |
| Parallelization | **W3** 的并发执行 + 汇总骨架 | 真写代码（近似映射，见下） |
| Orchestrator-workers | **W4** 验证「单 loop 够不够」时**明确判否** | 判否（不是漏掉） |
| Evaluator-optimizer | **W11** 的 judge + 重试 | 后期才写 |

**W3 的映射是近似的，别写成等号**
W3 是「一次 LLM 调用里发多个 `tool_calls`，由代码并发执行」—— 并发是**模型**决定的；
parallelization 是「代码并发多次 LLM 调用」—— 并发是**代码**决定的。
两者共享「并发 + 汇总」骨架，但决策方不同。W3 验收时如果混为一谈，会验错东西。

**「不用」也是答案，而且是这五行里最值钱的一行**
它把 orchestrator-workers 从「以后可能用到」变成「W4 有验证点的否定判断」，防的就是「为复杂而复杂」。

---

## A5 · 错题本：这次改掉的 3 个错误认知

| 原来以为 | 实际 | 为什么会错 |
|---|---|---|
| Routing 也是「把任务拆解后分下去」 | Routing 是**选一个**处理者，任务一刀没切。反例就在本项目：W6 模型路由是同一个请求只换模型 | 「分给不同的 LLM」听起来像拆解，其实拆解的定义是「每块只承担整体的一部分，最后要合并」 |
| Orchestrator = 多个 LLM + 聚合结果 | Parallelization 也满足这条。真判据是「**清单谁定**」，而且 orchestrator 可能只拆出 1 个 | 拿**拓扑**当本质。原文自己都说这俩 "topographically similar" |
| Routing 是 orchestrator 的低配版，能力上来就升级 | 两者是**不同的决策点**（选哪个 vs 拆几个），不在同一条成熟度阶梯上 | 名字像层级，且都涉及「分派」 |

> 一条推论：**不要因为「模式更重」就选它**。orchestrator 不是 routing 的升级版，是另一个问题的答案。

---

## A6 · 闭卷自测（10 题，答完再展开）

1. 一句话说出 workflow 与 agent 的分界线。
2. 「先判难易，难走 reasoning 模型、易走 flash」是哪种模式？它把任务拆开了吗？
3. 「把 diff 交给写死的 4 个 reviewer prompt 并行审」是哪种？若改成「先让模型列该审哪些方面，再审」呢？
4. Orchestrator 这次只派出 1 个 worker，它还是 orchestrator 吗？为什么？
5. 代码里出现 `for t in plan`（`plan` 来自 LLM）说明什么？
6. 五种里哪一种最容易「为了复杂而复杂」？给它一个具体的翻车场景。
7. Evaluator-optimizer 的循环由谁控制？它凭什么还算 workflow？
8. 原文 agent 定义里 maintaining control over **什么**？这个词为什么重要？
9. 我的文档辅导 Agent 第一版该用哪几种？为什么不用 agent？
10. Parallelization 的两个变体分别是什么？各自解决什么问题？

<details>
<summary>答案</summary>

1. 谁决定下一步：代码 = workflow，模型 = agent。
2. Routing。**没拆**——同一个请求整体换模型，任务没被切成部分，也不需要合并。
3. 前者 Parallelization（sectioning）；后者 Orchestrator-workers（清单由模型按输入现算）。
4. 还是。判据不是「几个」，是「数量在运行前知不知道」——代码事先不知道会是 1 个。
5. 循环边界是模型输出 → 这是 orchestrator 的指纹。
6. Orchestrator-workers。翻车场景：本来 3 个固定子任务就够，却让它每次现拆，结果拆出 7 个互相重叠的任务，成本翻倍、结果冲突，最后综合步骤把冲突糊成一段通顺的错答案。
7. 循环结构由**代码**写死（生成 → 评估 → 未达标再来），LLM 只提供「够不够好」这个信号。结构固定，所以是 workflow。
8. how —— 「怎么完成」。因为分界线正是「谁掌控 how」：代码掌控 = workflow，模型掌控 = agent。
9. Prompt chaining + routing。不用 agent 的理由：输入类别可枚举、路径可预先写清，agent 的灵活性换不来收益，只带来成本和不可预测性。
10. Sectioning（拆成独立子任务并行，解决**速度**）+ Voting（同一任务跑多次，解决**置信度**）。

</details>

---

## A7 · 待验证 / 还不确定

- [ ] **orchestrator 我是否真的不需要** —— W4「单 loop vs 多 agent」时用真实任务验证，别提前下结论
- [ ] **W3 并行工具调用 vs parallelization 的边界** —— W3 验收时确认二者不是同一件事（见 A4）
- [ ] **voting 在我项目里有没有用武之地** —— 候选：多 prompt 审稿 / 答案自检；W11 评估周回看
- [ ] **我的 routing 类别表到底怎么划** —— 「概念题 / 代码题 / 闲聊」够不够？长尾掉进 else 怎么办？W6 定稿
- [ ] agent 的 ground truth 从哪来 —— 我的项目里工具返回够不够当 ground truth？W3 之后回答

---



# Part B · KP1 消息协议 I ⬜

> 这一段是**骨架**，边读文档边填。别先看我给的提示再猜答案 —— 提示只告诉你「该从文档里抠什么」。

## B1 · 模型清单

> **一句话**：`/models` 只给**能力**，不给**价格**。这是两个源，别指望一个接口搞定。

### B1-1 · 能力（来源：`GET /models`，机器可读，会变）

按 2026-11-04 的响应转录（**纯转录，无判断** —— 这一节的价值不在填，在 B1-3）：

| 模型 id | name | 上下文 | 最大输出 | 输入模态 | effort（档位 / 默认） |
|---|---|---|---|---|---|
| `deepseek-flash` | DeepSeek-V4.1-Flash | 1,048,576 | 393,216 | text + **image** | low / high / max，默认 **high** |
| `deepseek-v4-pro` | DeepSeek-V4-Pro | 1,048,576 | 393,216 | text | low / high / max，默认 **high** |

> 响应原文存进 `week1/cases/models.json`。**模型列表会变**，笔记里只留结论，别留「我记得是这样」。
> 注意「最大输出 393,216」是**上限**，不是默认值：不设 `max_tokens` 时，非思考模式默认 8K、思考模式默认 64K（`reasoning_effort=max` 时 128K）。成本公式里的「最坏情况」要按**你实际会设的那个值**算。

### B1-2 · 价格（来源：定价页，人读，也会变）

接口**没有**价格字段 —— 这是设计如此，不是你找错了地方。能力是机器可读的契约，价格是商务信息，从来不放同一个地方。

地址见计划第 115 行：`api-docs.deepseek.com/zh-cn/quick_start/pricing`
以高峰期调用为主：

| 模型 id | 输入（缓存未命中） | 输入（缓存命中） | 输出 | 币种 / 单位 | 抄录日期 |
|---|---|---|---|---|---|
| `deepseek-flash` | 2 | 0.04 | 8 | RMB / 百万 token | 2026-11-04 |
| `deepseek-v4-pro` | 9 | 0.3 | 27 | RMB / 百万 token | 2026-11-04 |

> 三个坑：
> 1. **输入价必须分两列**。缓存命中/未命中不是一个价，差好几倍。只抄一个数，D5 的成本公式会系统性偏高。
> 2. **价格会变**，「抄录日期」不是装饰。以后对不上账，先看它是不是去年的。
> 3. **别靠模型名猜贵贱**。`flash` 看着便宜也只是看着。

### B1-3 · 「我打算用它做什么」——这一列不是查出来的

前五列是事实，这一列是**判断**。判断得有依据，依据就在你刚拉到的响应里 —— 三条，一条比一条咬人：

**约束 1：`effort.default_level = "high"`**

不显式设 `effort`，默认走 high。对简单请求，这意味着你在为「用不上的思考」付钱。

> 我的判断：哪些请求我会显式降到 `low`？

**约束 2：`input_modalities` 两家不一样**

flash 是 `["text","image"]`，pro 只有 `["text"]`。
→ 图片输入**必须**走 flash。这不是偏好，是能力边界。

> 我的判断：我的文档辅导项目要不要吃截图？

**约束 3：`api_capabilities.anthropic_messages` 两家策略不同**

| 模型 | `system_prompt_update` | `tool_update` |
|---|---|---|
| `deepseek-flash` | `in-history` | `addition-only` |
| `deepseek-v4-pro` | `leading-only` | `leading-only` |

读法：`leading-only` = **只能在开头定死，中途不能改**；`in-history` = 可以作为历史消息更新；`addition-only` = 只能追加，不能删改。

> 会咬到两处：**W5** 上下文压缩想改 system 里的约束 → pro 改不了；**W3** 想运行时动态加载工具 → pro 加不了。

**我的判断表**（填完才算做完 B1）

| 我要做的事 | 需要上面哪条能力 | 该选哪个模型 |
| --- | --- | --- |
| 请求大模型时将图片作为附件上传 | 处理图片 | deepseek-flash |
| 在 agent 循环中新增 tool 工具 | 模型 tool 列表需要更新 | deepseek-flash |
| agent 引入新的任务约束 | 系统提示词改变 | deepseek-flash |
| 单轮长文档分析 / 高难推理；工具集与 system 固定、不吃图 | 需要更强推理，且不触发上述三条限制 | deepseek-v4-pro |

> 前三条全落在 flash 上，说明 pro 的适用面很窄：**只有「不中途改 system、不中途加工具、不吃图」时才能用 pro**。第四行是为了让这张表有区分度——三行同答案，说明取舍还没做完。

**判据**：三条约束里，至少两条会直接改变你 W3 / W5 的架构。一条都看不出 = 表填了，但没读懂。


---

## B2 · role × 字段矩阵

> 口径：只记**请求侧**（我发出去的 `messages`）。响应侧见 B2.3。
> 重要度沿用计划的 P0/P1/P2：P0 = 写错就跑不通；P1 = 能调试；P2 = 查一下即可。

### B2.1 字段表

| role | `content` | `tool_calls` | `tool_call_id` | 出处 | 重要度 |
|---|---|---|---|---|---|
| `system` | 必填，string | 无此字段 | 无此字段 | API 文档 · System message 分支 | P2 |
| `user` | 必填；string 或 block[]（`text` / `image_url` / `file`）。**图片仅限此 role** | 无此字段 | 无此字段 | API 文档 · User message 分支；图像理解指南：「图片仅支持出现在 `user` 消息中，`system` 或 `assistant` 携带图片会返回 400」 | P0 |
| `assistant` | 必填，可为 `null` 或 `""`（实测 DeepSeek 带 `tool_calls` 时返回 `""`） | 可选；`object[]`，元素含 `id` / `type` / `function.name` / `function.arguments`（**字符串**） | 无此字段，用 `tool_calls[].id` 回填给 `tool` 消息 | 响应 schema；Tool Calls 指南样例；实测 2026-11-08 | P0 |
| `tool` | 必填，string | 无此字段 | 必填，string，等于 `tool_calls[].id` | API 文档 · Tool message 分支；Tool Calls 指南示例 | P0 |

> **assistant 消息由谁产生**：内容只能由模型生成。客户端不能凭空造一条「模型没发过」的 `tool_calls` 插进历史中间 —— Chat Completions 不支持（Tool Calls 指南），Anthropic / Responses 支持。
> 但**回传时必须由客户端构造**：把模型返回的 message 序列化回 `messages`，这正是 `to_api()` 的职责。两件事不矛盾。

### B2.2 配对规则（矩阵表达不了，但决定 `validate_sequence()` 怎么写）

| # | 规则 | 依据 | 重要度 |
|---|---|---|---|
| R1 | `tool.tool_call_id` 必须等于某条 `assistant.tool_calls[].id` | Tool Calls 指南：`{"role":"tool","tool_call_id": tool.id, ...}` | P0 |
| R2 | 每个 `tool_call` 必须有且只有一条对应 `tool` 消息，且紧跟该 `assistant` 之后 | 由 R1 推出；文档未明写，D2 B 段实测 | P0 |
| R3 | `assistant.content` 带 `tool_calls` 时**原样回传**，不要归一化 | 实测 2026-11-08：`content=''`；OpenAI 常见 `null`；schema 标 `string \| null` | P0 |

R2 的两种违反形式，就是「坏序列」的两类：

- 有 `assistant(tool_calls)` 但没有 `tool` → 漏回填
- `tool` 出现在声明的 `assistant` 之前 → 顺序错

### B2.3 自测

1. `assistant` 的 `content` 在什么时候可以是 `null`？
2. 一条 `assistant` 带 2 个 `tool_calls`，后面要跟几条 `tool` 消息？
3. `tool` 消息能不能直接跟在一个 `user` 消息后面？
4. `tool_call_id` 依存于哪个字段？

<details>
<summary>答案</summary>

1. 带 `tool_calls` 时。实测 DeepSeek 返回 `""`，OpenAI 常见 `null`；原样回传，不要归一化。（R3）
2. 2 条，各带一个对应的 `tool_call_id`。（R2）
3. 不能。它的 `tool_call_id` 会找不到来源，违反 R1。（可由 R1/R2 推出，保留是为了检验推理链）
4. `assistant.tool_calls[].id`。（R1）
</details>

### B2.4 文档缺陷：请求 schema 的 assistant 分支漏了 `tool_calls`

- **现象**：Request → `messages` → Assistant message 只列 `content` / `role` / `name` / `prefix` / `reasoning_content`。
- **结论**：字段存在，且必须携带。
- **最强证据**：Tool Calls 指南样例 `messages.append(message)`，其中 `message` 来自 `response.choices[0].message`，带 `tool_calls`。该示例可直接运行；若请求不支持，官方示例必返回 400。
- **旁证**：响应 schema 列出 `message.tool_calls`；`/chat/completions` 无状态，历史须客户端拼接。
- **验证（5 分钟）**：跑该样例，第二次请求前 `print(messages)`，确认含 `tool_calls` 且返回 200。

## B3 · Tool Calls
详见代码：week1_day1/tool_calls_test.py。
调用具体流程：
1、第一次请求：request body中携带tools,LLM判断是否需要调用工具。
2、如果需要调用则返回一个finish_reason为tool_calls的对象。解包后主体为`ChatCompletionMessage`，结构如下：
```json
//ChatCompletionMessage
{
  "content" : "",
  "role" : "assistant",
  "tool_calls" : [ {
    "id" : "call_00_0NG8h0FWoB2XpqSAA9127318",
    "function" : {
      "arguments" : "{\"location\": \"Hangzhou, Zhejiang\"}",
      "name" : "get_weather"
    },
    "type" : "function",
    "index" : 0
  } ]
}
```
3、用户根据`ChatCompletionMessage.tool_calls[]`获取需要调用工具
4、本地代码调用工具，将拼装role tool，结构如下
```json
{
"role": "tool", 
"tool_call_id": tool.id,  //tool.id值为call_00_0NG8h0FWoB2XpqSAA9127318
"content": "24℃"
}
```
5、将`ChatCompletionMessage`，以及拼装好的role tool按顺序添加到messages中，第二次请求模型，最终返回结构
总结：
告诉模型有的工具-》LLM判断是否调用，如果需要调用function-》用户本地调用function，将结果返回给LLM-》LLM输出最终结论

> 两个字段细节（实测）：
> - `arguments` 是 JSON **字符串**，不是对象。用之前要 `json.loads(arguments)`。这条决定 `ToolCall.arguments: str` 的字段设计，也决定 D3 分片拼接。
> - `content` 返回 `""` 而不是 `null`。回传时原样带回去，不要归一化。


## B4 · KP1 三个问题的初答（**允许错，D2 回来推翻**）

> 现在就用三句话答，不要查证。D2 写 `messages.py` 时会拿真实报错打你的脸 —— 那个打脸过程才是 KP1 的价值。

**Q1** 一次工具调用，`messages` 里到底多了几条消息？分别是哪几条？

> 我的初答：两条。一条模型返回的将ChatCompletionMessage，一条用户自己新增的role为tool的把function结果返回给LLM

**Q2** 如果我把 `tool` 消息的内容塞进一条 `user` 消息（`"Observation: 北京晴"`），会发生什么？

> 我的初答：LLM期望是tool角色返回function结果，如果把这个结果放到user角色里面，那么LLM拿不到结果了啊

**Q3** `finish_reason` 有几种取值？每一种决定我的循环该继续还是该停？

> 我的初答：根据文档介绍有stop，tool_calls，length，content_filter，insufficient_system_resource，aborted。实际使用见到了stop，tool_calls

| 取值 | 循环里该做什么 |
|---|---|
| `stop` | 结束本轮，把 `content` 返回给用户 |
| `tool_calls` | 执行工具 → 回填 `tool` → 继续循环 |
| `length` | 截断。不能当成功：缩输入 / 加 `max_tokens` 重试，或告知用户 |
| `content_filter` | 停。告知用户内容被过滤 |
| `insufficient_system_resource` | 退避重试 |
| `aborted` | 重试，或告知用户已中断 |

> 实测只见过前两种。后四种造不出来，不代表不会出现——线上日志里出现时要在 5 秒内认出。

---
# Part C · 今日复盘（3 条，最后 10 分钟）

1. **今天最有用的一个判据**：tool_calls代码验证
2. **还没想通的**：流式下 arguments 怎么按 index 拼
3. **明天开工先做什么**：按照D2要求学习

---

## 附录 · 原始摘录与图解（抄书部分，可删）

<details>
<summary>展开：5 张原文图 + 我的初版摘录（含 2 处已知错误）</summary>

**agent**：依靠 LLM 动态指挥自身流程和工具使用，在完成任务的前提下，保持对系统的整体控制。
⚠️ `maintaining control over how` 应译作「对**怎么完成**的控制权」，不是「对系统的整体控制」。

<img src="assets/19a84785281f83c8876eac4fe63745f9.png" width="1278" height="538" alt="agent">

**workflow**：通过预定义的代码路径协调 LLM 和工具的系统。

---

**prompt chaining**：任务分解为一系列步骤，每个 LLM 调用处理前一个的输出；中间可加程序检查（gate）。
⚠️ 「通过降低延迟以获得更高的准确性」方向写反了 —— 原文 `trade off latency for higher accuracy` = **用更高的延迟换更高的准确率**（多花几次串行调用的时间，让每次调用只做一件更简单的事）。

<img src="assets/f03abb440842ffce86b05cd3d39d005b.png" width="1340" height="618" alt="prompt chaining">

**routing**：对输入分类（整个任务进、整个任务出，只有一个 LLM call 执行任务），再导向专门的后续任务。本质是**选一个处理者**。
⚠️ 「何时用」原文是两个条件缺一不可：① 存在明显、适合分开处理的类别；② **分类这一步本身能做准**（LLM 或传统分类器都行）。初版把②写成了结果。

<img src="assets/6cc8eaee3d7a19912dcce1de3b1016bb.png" width="1362" height="637" alt="routing">

**parallelization**：多个 LLM 同时处理，再由程序汇总；并发数是提前规定好的。
⚠️ 漏了第二个变体 **voting**（同一任务跑多次拿多样输出）。
原文两个变体：Sectioning / Voting。

<img src="assets/47806b6ee59e372314850a74f8468a7a.png" width="1297" height="541" alt="parallelization">

**orchestrator-workers**：中央 LLM 动态拆解任务、委派给 worker、最后汇总。子任务数事先不知道。
关键区别：结构与 parallelization 相似，但**子任务不是预先定义的**，由编排器按具体输入决定。

<img src="assets/d7ad430cf094a6eadcebac6b68967bb3.png" width="1334" height="687" alt="orchestrator">

**evaluator-optimizer**：循环中一个 LLM 生成、另一个审核并反馈，不断优化输出。
何时用：有明确评估标准，且「把问题说清楚」确实能改进输出（原文还给了两个 good-fit 信号）。

<img src="assets/a18b36e32936f3c734ed1d5ad5f5acb4.png" width="1318" height="662" alt="evaluator-optimizer">

</details>
