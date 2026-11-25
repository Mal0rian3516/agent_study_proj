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

def trim_history(msgs: list[Message], keep_rounds: int) -> list[Message]:
    """按轮次保留，绝不切断 assistant(tool_calls) 与 tool 的配对。"""