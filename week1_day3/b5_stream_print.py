"""B5：接真实流，用 parse() 逐帧打印 content，并测 TTFT。

TTFT 定义：从发请求到收到第一个非空 content 的时间。
跑 5 次取中位数，把结果填进 week1_day3.md 的 Part C 第 3 题。

运行：
    /home/ai3060/miniconda3/envs/wildAi_py310/bin/python week1_day3/b5_stream_print.py
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from common_util.llm_client import client
from b3_sse_parser import parse

MODEL = "deepseek-flash"
PROMPT = "用三句话解释什么是 SSE"
RUNS = 5


def run_once():
    """跑一次流式请求，打印 content，返回 TTFT（秒）；没收到 content 返回 None。"""
    t0 = time.perf_counter()
    ttft = None

    with client.chat.completions.with_streaming_response.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT}],
        stream=True,
        extra_body={"thinking": {"type": "disabled"}},
    ) as resp:
        for ev in parse(resp.iter_bytes()):
            obj = json.loads(ev["data"])
            choices = obj.get("choices") or []
            if not choices:          # include_usage 的纯 usage 块没有 choices
                continue
            delta = choices[0].get("delta") or {}
            text = delta.get("content")
            if not text:
                continue
            if ttft is None:
                ttft = time.perf_counter() - t0
            print(text, end="", flush=True)

    print()
    return ttft


def main():
    values = []
    for i in range(1, RUNS + 1):
        ttft = run_once()
        if ttft is None:
            print(f"run {i}: 没有收到非空 content")
        else:
            values.append(ttft)
            print(f"run {i}: TTFT = {ttft:.3f}s")
        print()

    if not values:
        raise SystemExit("5 次都没有收到 content，检查网络或 API key")

    print(f"TTFT 中位数（{len(values)} 次有效）：{statistics.median(values):.3f}s")
    print("全部：", [round(v, 3) for v in values])


if __name__ == "__main__":
    main()
