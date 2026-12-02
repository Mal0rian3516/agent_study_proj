from dataclasses import dataclass, field, fields
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str          # 原始 JSON 字符串，不要提前 parse（可能不完整），本质是分片到达的，比如：片1: ""，
                            #片1: ""，片2: "{\"loc"，片3: "ation\": \"Han"，片4: "gzhou, Zhejiang\"}"
    

@dataclass  
class Message:
    role: Role
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    tool_call_id: str | None = None      # 仅 role == "tool"


    def to_api(self) -> dict[str, Any]:
        # 将类转换为API的输入
        # 注意：tool_call_id 只有 role == "tool" 才有，其他 role 消息没有
        d: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_calls:
            d["tool_calls"] = [
                    {"id": tc.id, 
                    "function":{
                        "name": tc.name, 
                        "arguments": tc.arguments,
                    },
                    "type": "function",
                    }
                for tc in self.tool_calls]
        if self.tool_call_id is not None:
            d["tool_call_id"] = self.tool_call_id
        return d


    @classmethod
    def from_api(cls, d: dict[str, Any]) -> "Message":
        # 利用API的输出构建类
        known = {f.name for f in fields(cls)}
        kwargs = {k: v for k, v in d.items() if k in known}
        kwargs["tool_calls"] = [
            ToolCall(
                id=tc["id"],
                name=tc["function"]["name"],
                arguments=tc["function"]["arguments"],
            )
            for tc in kwargs.get("tool_calls") or []
        ]
        return cls(**kwargs)


def validate_sequence(msgs: list[Message]) -> None:
    """违反约束就 raise，消息里要写清楚是哪一条坏了。
    必须能抓到 4 类：
    1. tool 消息的 tool_call_id 找不到对应的 assistant.tool_calls
    2. assistant 有 tool_calls，但后面没有足够的 tool 消息
    3. tool 消息出现在 assistant 之前
    4. assistant 既无 content 又无 tool_calls
    """
    # 还没被 tool 消息回应的 tool_call_id -> 它出自哪个 assistant 消息
    pending: dict[str, int] = {}

    def describe_pending() -> str:
        return ", ".join(f"{cid!r}(来自 msgs[{idx}])" for cid, idx in pending.items())

    for i, msg in enumerate(msgs):
        if msg.role == "assistant":
            # 4. assistant 既无 content 又无 tool_calls（content="" 也算空）
            if not msg.content and not msg.tool_calls:
                raise ValueError(
                    f"[第4类] msgs[{i}] assistant 既无 content 又无 tool_calls"
                )

            # 2. 上一个 assistant 的 tool_calls 还没被回应完，就来了新的 assistant
            if pending:
                raise ValueError(
                    f"[第2类] msgs[{i}] assistant 之前有 tool_calls 缺少 tool 回应: "
                    f"{describe_pending()}"
                )

            for tc in msg.tool_calls:
                pending[tc.id] = i
            continue

        if msg.role == "tool":
            # 3. tool 消息前面根本没有带 tool_calls 的 assistant
            if not pending:
                raise ValueError(
                    f"[第3类] msgs[{i}] tool 消息（tool_call_id={msg.tool_call_id!r}）"
                    f"之前没有可配对的 assistant.tool_calls"
                )
            # 1. 有 assistant.tool_calls，但 id 对不上
            if msg.tool_call_id not in pending:
                raise ValueError(
                    f"[第1类] msgs[{i}] tool 消息的 tool_call_id={msg.tool_call_id!r} "
                    f"找不到对应的 assistant.tool_calls，待回应的有: {describe_pending()}"
                )
            del pending[msg.tool_call_id]
            continue

        # system / user：中间不该夹着没被回应的 tool_calls
        if pending:
            raise ValueError(
                f"[第2类] msgs[{i}] {msg.role} 消息之前有 assistant.tool_calls 缺少 tool 回应: "
                f"{describe_pending()}"
            )

    # 2. 序列结束时还有 tool_calls 没被回应（后面没有足够的 tool 消息）
    if pending:
        raise ValueError(
            f"[第2类] 序列结束时仍有 assistant.tool_calls 缺少 tool 回应: {describe_pending()}"
        )


def trim_history(msgs: list[Message], keep_rounds: int) -> list[Message]:
    """按轮次保留，绝不切断 assistant(tool_calls) 与 tool 的配对。"""
    # 开头的 system 永远保留
    prefix_end = 0
    while prefix_end < len(msgs) and msgs[prefix_end].role == "system":
        prefix_end += 1
    prefix = msgs[:prefix_end]

    if keep_rounds <= 0:
        return list(prefix)

    # 每一轮从 user 消息开始；在 user 处下刀，天然不会拆开 assistant + tool
    starts = [i for i in range(prefix_end, len(msgs)) if msgs[i].role == "user"]
    if len(starts) <= keep_rounds:
        return list(msgs)

    cut = starts[-keep_rounds]
    return list(prefix) + list(msgs[cut:])