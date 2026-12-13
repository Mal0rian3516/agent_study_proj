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

    ## 使用 iter_bytes()方法获取chunked解码后的数据，已经不是原始的字节流。
    # 而是经由 HTTP 客户端库解码掉 chunked 之后的应用层字节
    # 原始的字节流采用iter_raw()
    for i, b in enumerate(resp.iter_bytes()):
        print(f"{i:02d} len={len(b):4d} head={b[:36]!r} tail={b[-16:]!r}")