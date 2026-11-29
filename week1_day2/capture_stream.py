import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common_util.llm_client import client

CASES = Path(__file__).resolve().parent / "cases"


def grab(path, **extra):
    with client.chat.completions.with_streaming_response.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": "数到五"}],
        stream=True,
        **extra,
    ) as resp:
        with open(path, "w", encoding="utf-8") as f:
            for line in resp.iter_lines():
                f.write(line + "\n")
    print("wrote", path)



# # 默认思考模式
# grab(CASES / "stream_raw.txt")
# grab(CASES / "stream_usage.txt", stream_options={"include_usage": True})

# 非思考模式抓包，与上面的两个抓包代码2选1执行
grab(CASES / "stream_nothink.txt",
     extra_body={"thinking": {"type": "disabled"}})
