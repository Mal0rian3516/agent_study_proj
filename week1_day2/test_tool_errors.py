"""D2 Part B：三类 tool_calls 错误，顺便把坏 case 落盘给 D3 用。"""
import json
import sys
from pathlib import Path

import pytest
from openai import BadRequestError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common_util.llm_client import chat_raw

BASE_DIR = Path(__file__).resolve().parent
CASES = BASE_DIR / "cases"


def load(name):
    with open(CASES / f"{name}.json", encoding="utf-8") as fp:
        return json.load(fp)


def test_missing_tool_message():
    """坏序列 1：assistant(tool_calls) 后面没有 tool。"""
    msgs = load("one_tool")[:2]               # 留作 D3 的证物

    with pytest.raises(BadRequestError) as ei:
        chat_raw(msgs)

    msg = str(ei.value)
    assert "must be followed by tool messages" in msg
    assert "insufficient tool messages" in msg


def test_wrong_tool_call_id():
    """坏序列 2：tool 消息的 id 对不上。"""
    msgs = load("one_tool")
    msgs[2]["tool_call_id"] = "312312"

    with pytest.raises(BadRequestError) as ei:
        chat_raw(msgs)

    msg = str(ei.value)
    assert "did not have response messages" in msg
    assert "312312" in msg                    # 服务端会把错 id 还回来


def test_partial_tool_messages():
    """坏序列 3：2 个 tool_calls，只回 1 条。"""
    msgs = load("one_tool")
    tc = msgs[1]["tool_calls"][0]
    msgs[1]["tool_calls"] = [tc, {**tc, "id": "call_second"}]

    with pytest.raises(BadRequestError) as ei:
        chat_raw(msgs)

    assert "insufficient tool messages" in str(ei.value)

if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))