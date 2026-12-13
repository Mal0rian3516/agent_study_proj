"""D3 A2：trim_history 的验收测试。

fixture：cases/history_10rounds.json
    system + 10 轮；奇数轮 1 个工具，偶数轮 2 个工具且 tool 回复倒序。
    共 46 条消息，15 个 tool_call / 15 条 tool。

A2 的三条规则：
    1. keep_rounds 按 user 回合计数，不是消息条数
    2. system 永远保留
    3. 一轮里的 assistant(tool_calls) + tool 要么全留，要么全裁

运行：
    pytest week1_day3/a2_test_trim_history.py -v
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "week1_day2"))

from message import Message, trim_history, validate_sequence

FIXTURE = ROOT / "week1_day3" / "cases" / "history_10rounds.json"


def load():
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return [Message.from_api(m) for m in raw]


def snapshot(msgs):
    return [Message.from_api(m.to_api()) for m in msgs]


@pytest.mark.parametrize("k", range(1, 11))
def test_keep_last_k_rounds(k):
    msgs = load()
    before = snapshot(msgs)
    out = trim_history(msgs, k)

    assert msgs == before                       # 输入没被改
    assert out[0].role == "system"              # system 还在
    assert sum(m.role == "user" for m in out) == k

    first = next(m for m in out if m.role != "system")
    assert first.content.startswith(f"第{11 - k}轮")

    # 每个保留轮都必须带完整工具配对
    calls = sum(len(m.tool_calls) for m in out if m.role == "assistant")
    tools = sum(1 for m in out if m.role == "tool")
    assert tools == calls
    replied = {m.tool_call_id for m in out if m.role == "tool"}
    for m in out:
        for tc in m.tool_calls:
            assert tc.id in replied

    validate_sequence(out)                      # 不抛


@pytest.mark.parametrize("k", [10, 20])
def test_keep_more_than_rounds(k):
    msgs = load()
    assert trim_history(msgs, k) == msgs


def test_zero_keeps_system_only():
    """A2 没规定 0；按「0 轮 = 只剩 system」定。"""
    out = trim_history(load(), 0)
    assert [m.role for m in out] == ["system"]


def test_last_round_complete():
    """k=1 时最后一轮（偶数轮，2 个工具）必须整轮保留。"""
    out = trim_history(load(), 1)
    assert [m.role for m in out] == [
        "system", "user", "assistant", "tool", "tool", "assistant",
    ]

if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"])) 