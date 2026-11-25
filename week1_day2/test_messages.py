import json
import os

import pytest

from message import Message

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CASES = ["one_tool","text"]


def _load(name):
    with open(os.path.join(BASE_DIR, "cases", f"{name}.json"), encoding="utf-8") as fp:
        return json.load(fp)


# ---- 1. 无损往返：D2 的主判据 ----
@pytest.mark.parametrize("name", CASES)
def test_roundtrip(name):
    raw = _load(name)
    got = [Message.from_api(m) for m in raw]
    assert [m.to_api() for m in got] == raw


# ---- 2. arguments 必须是合法 JSON 的字符串 ----
@pytest.mark.parametrize("name", CASES)
def test_arguments_is_json_string(name):
    for m in (Message.from_api(x) for x in _load(name)):
        for tc in m.tool_calls:
            assert isinstance(tc.arguments, str)
            json.loads(tc.arguments)


# ---- 3. content 的键与值都原样保留 ----
@pytest.mark.parametrize("name", CASES)
def test_content_key_preserved(name):
    raw = _load(name)
    got = [Message.from_api(m) for m in raw]
    for r, m in zip(raw, got):
        assert m.content == r.get("content")
        assert ("content" in r) == ("content" in m.to_api())


# ---- 4. content 为 null 时不省键（不依赖 fixture）----
def test_null_content_roundtrip():
    raw = {"role": "assistant", "content": None}
    assert Message.from_api(raw).to_api() == raw


# ---- 5. tool_calls 走 API 的 wire format（不依赖 fixture）----
def test_tool_calls_wire_format():
    raw = {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {"name": "get_weather", "arguments": "{}"},
            }
        ],
    }
    m = Message.from_api(raw)
    assert m.tool_calls[0].name == "get_weather"
    assert m.tool_calls[0].arguments == "{}"
    assert m.to_api() == raw


# ---- 6. case 数据本身是否符合 API 形状 ----
def test_case_data_matches_api_shape():
    for r in _load("one_tool"):
        for tc in r.get("tool_calls") or []:
            assert {"id", "type", "function"} <= set(tc), f"缺字段: {tc.keys()}"
            assert {"name", "arguments"} <= set(tc["function"]), f"function 缺字段: {tc['function'].keys()}"


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))