# 通过 OpenAI 包调用接口
# https://api-docs.deepseek.com/zh-cn/api/create-chat-completion
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common_util.llm_client import chat

msg = chat(
    [{"role": "user", "content": "Say hello."}],
    max_tokens=32,
    temperature=0,
    stream=False,
)
print(msg)
