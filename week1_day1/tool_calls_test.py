# https://api-docs.deepseek.com/zh-cn/guides/tool_calls 演示代码
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# .env 在项目根；本文件在 week1_day1/ 下，所以向上两级
load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def send_messages(messages):
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=messages,
        tools=tools,
        extra_body={"thinking": {"type": "disabled"}},
    )
    return response.choices[0].message


client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
)

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get weather of a location, the user should supply a location first.",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "The city and state, e.g. San Francisco, CA",
                    },
                },
                "required": ["location"],
            },
        },
    },
]

messages = [{"role": "user", "content": "How's the weather in Hangzhou, Zhejiang?"}]
message = send_messages(messages)
print(f"User>\t {messages[0]['content']}")

# message 本质就是模型返回的，需要用户自己调用的 function
tool = message.tool_calls[0]
messages.append(message)
messages.append({"role": "tool", "tool_call_id": tool.id, "content": "24℃"})
message = send_messages(messages)
print(f"Model>\t {message.content}")

# ---- 往返验证：手工重建 assistant 消息，看最小 dict 能不能被接受 ----
msg = messages[1]
assistant_dict = {
    "role": msg.role,
    "content": msg.content,          # 注意：这里是 ""，不是 None
    "tool_calls": [
        {
            "id": tc.id,
            "type": tc.type,
            "function": {"name": tc.function.name, "arguments": tc.function.arguments},
        }
        for tc in msg.tool_calls
    ],
}

rebuilt = [messages[0], assistant_dict, messages[2]]
print(json.dumps(rebuilt, ensure_ascii=False, indent=2))
print("roundtrip =>", send_messages(rebuilt).content)