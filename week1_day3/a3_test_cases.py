"""D3 A3：四个 case 的无损往返 + 序列合法性。

对应 Week1 计划的 test_roundtrip_all_cases：
    text / one_tool / parallel_tools / tool_error

运行：
    pytest week1_day3/test_cases.py -v
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
print(ROOT)
sys.path.insert(0, str(ROOT / "week1_day2"))

from message import Message, validate_sequence

FILES = [
    ROOT / "week1_day2" / "cases" / "text.json",
    ROOT / "week1_day2" / "cases" / "one_tool.json",
    ROOT / "week1_day3" / "cases" / "parallel_tools.json",
    ROOT / "week1_day3" / "cases" / "tool_error.json",
]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_roundtrip_and_valid(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    got = [Message.from_api(m) for m in raw]

    assert [m.to_api() for m in got] == raw     # 无损往返
    validate_sequence(got)                      # 合法序列不抛
