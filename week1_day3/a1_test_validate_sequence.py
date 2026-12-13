"""A1：只按 week1_day3.md 的 A1 条件验收 validate_sequence。

A1 要求抓的 4 类：
    1. tool.tool_call_id 找不到对应的 assistant.tool_calls
    2. assistant 有 tool_calls，但后面 tool 消息不够
    3. tool 出现在声明它的 assistant 之前（推断，未实测）
    4. assistant 既无 content 又无 tool_calls（推断，未实测）

A1 的契约：
    违反就 raise ValueError，消息里带上「第几类」+ id / 第几条消息。
    注意：A1 没规定「第几类」必须写成 [2]，所以 [2]、第2类、类型2 都算。

运行：
    pytest week1_day3/a1_test_validate_sequence.py -v
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "week1_day2"))

from message import Message, validate_sequence

D2 = ROOT / "week1_day2" / "cases"


def load(path):
    return [Message.from_api(m) for m in json.loads(path.read_text(encoding="utf-8"))]


def error_of(msgs):
    with pytest.raises(ValueError) as ei:
        validate_sequence(msgs)
    return str(ei.value)


# A1 只给了 bad_seq / two_tools 两个 fixture，其余两类手工造
def type1_msgs():
    msgs = load(D2 / "one_tool.json")
    msgs[2].tool_call_id = "call_wrong"
    return msgs


def type3_msgs():
    msgs = load(D2 / "one_tool.json")
    return [msgs[0], msgs[2], msgs[1]]          # user, tool, assistant


def type4_msgs():
    msgs = load(D2 / "one_tool.json")
    return [msgs[0], Message(role="assistant", content=None)]


# ---------- 合法序列：不能误杀（A1 没写，但不误杀才谈得上能用） ----------

def test_valid_cases():
    validate_sequence(load(D2 / "text.json"))
    validate_sequence(load(D2 / "one_tool.json"))


# ---------- 四类坏序列 ----------

def test_type1_wrong_id():
    assert "call_wrong" in error_of(type1_msgs())


def test_type2_missing_all():
    """bad_seq：1 调 0 回。"""
    assert "call_00_U8r38" in error_of(load(D2 / "bad_seq.json"))


def test_type2_missing_one():
    """two_tools：2 调 1 回。"""
    assert "call_second" in error_of(load(D2 / "two_tools.json"))


def test_type3_tool_before_assistant():
    assert "call_00_U8r38" in error_of(type3_msgs())


def test_type4_empty_assistant():
    error_of(type4_msgs())


# ---------- A1 契约：报错要说清是第几类 ----------

def test_error_mentions_class():
    cases = {
        1: type1_msgs(),
        2: load(D2 / "bad_seq.json"),
        3: type3_msgs(),
        4: type4_msgs(),
    }
    missing = []
    for n, msgs in cases.items():
        msg = error_of(msgs)
        ok = any(re.search(p.format(n=n), msg) for p in (
            r"第\s*{n}\s*类",
            r"类型\s*{n}",
            r"(?<!\w)\[{n}\]",
        ))
        if not ok:
            missing.append(n)
    assert not missing, f"这些类的报错没写「第几类」: {missing}"


def show():
    """打印每个用例的实际结果，不跑 pytest。"""
    cases = [
        ("valid: text", load(D2 / "text.json")),
        ("valid: one_tool", load(D2 / "one_tool.json")),
        ("type1: wrong id", type1_msgs()),
        ("type2: missing all", load(D2 / "bad_seq.json")),
        ("type2: missing one", load(D2 / "two_tools.json")),
        ("type3: tool first", type3_msgs()),
        ("type4: empty assistant", type4_msgs()),
    ]
    for name, msgs in cases:
        try:
            validate_sequence(msgs)
            print(f"{name:28} PASS")
        except ValueError as e:
            print(f"{name:28} RAISE  {e}")


if __name__ == "__main__":
    if "--show" in sys.argv:
        show()
    else:
        raise SystemExit(pytest.main([__file__, "-v"]))
