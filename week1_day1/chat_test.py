# 通过OpenAI包调用接口
# Set DEEPSEEK_API_KEY to your API key before running this example.
# https://api-docs.deepseek.com/zh-cn/api/create-chat-completion中的演示代码
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# .env 在项目根；本文件在 week1_day1/ 下，所以向上两级
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url="https://api.deepseek.com",
    timeout=60.0,
)

response = client.chat.completions.create(
    model="deepseek-flash",
    messages=[{"role": "user", "content": "Say hello."}],
    max_tokens=32,
    temperature=0,
    stream=False,
    extra_body={"thinking": {"type": "disabled"}},
)
print(response)