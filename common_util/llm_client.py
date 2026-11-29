"""统一的 DeepSeek 客户端封装，各 week 目录下的脚本直接复用。

用法：
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from llm_client import chat

    msg = chat([{"role": "user", "content": "Say hello."}])
    msg = chat(messages, tools=tools)
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

MODEL = "deepseek-flash"

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
    timeout=60.0,
)

def chat_raw(messages, tools=None, **overrides):
    """返回完整 response —— 要看 finish_reason / usage 时用这个。"""
    kwargs = {
        "model": MODEL,
        "messages": messages,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    if tools:
        kwargs["tools"] = tools
    kwargs.update(overrides)
    return client.chat.completions.create(**kwargs)


def chat(messages, tools=None, **overrides):
    """只要 assistant message 时用这个。"""
    return chat_raw(messages, tools=tools, **overrides).choices[0].message