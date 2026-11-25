"""抓真实响应，生成 cases/*.json。

原则：case 存的是「要发回去的 messages 序列」，不是原始响应体。
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
CASES_DIR = BASE_DIR / "cases"
CASES_DIR.mkdir(exist_ok=True)

load_dotenv(BASE_DIR.parents[1] / ".env")

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather of a location, the user should supply a location first.",
            "parameters": {
                "type": "object",
                "properties": {"location": {"type": "string"}},
                "required": ["location"],
            },
        },
    },
]


def call(messages, tools=None):
    kwargs = dict(
        model="deepseek-flash",
        messages=messages,
        extra_body={"thinking": {"type": "disabled"}},
    )
    if tools:
        kwargs["tools"] = tools
    return client.chat.completions.create(**kwargs).choices[0].message


def assistant_dict(msg):
    """SDK 响应对象 → 能发回去的 assistant 消息。只保留契约字段。"""
    d = {"role": msg.role, "content": msg.content}
    if msg.tool_calls:
        d["tool_calls"] = [
            {
                "id": tc.id,
                "type": tc.type,
                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
            }
            for tc in msg.tool_calls
        ]
    return d


def dump(name, data):
    path = CASES_DIR / f"{name}.json"
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    print(f"wrote {path}")


# ---- case 1：纯文本 ----
user = {"role": "user", "content": "Say hello."}
reply = call([user])
dump("text", [user, assistant_dict(reply)])

# ---- case 2：单工具 ----
user = {"role": "user", "content": "How's the weather in Hangzhou, Zhejiang?"}
reply = call([user], TOOLS)
assert reply.tool_calls, "模型没调工具，重跑或换个问法"
tc = reply.tool_calls[0]
tool_msg = {"role": "tool", "tool_call_id": tc.id, "content": "24℃"}
dump("one_tool", [user, assistant_dict(reply), tool_msg])