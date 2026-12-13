"""B4：三份 fixture 的事件数 + 每个字节切分 + 格式边界回归测试。

fixture 直接用 week1_day2/cases/ 下的原始抓包，不复制：
    stream_raw.txt       77 行 data / 76 个事件（最后一行是 [DONE]）
    stream_usage.txt     59 行 data / 58 个事件（include_usage=True）
    stream_nothink.txt   33 行 data / 32 个事件（thinking 关闭，含 4 字节 😊）

为什么比较整个事件列表，而不是只比 len：
    一个「按 chunk 单独 splitlines()」的错实现，仍可能产出数量正确的事件，
    但 data 会被截断；只比数量抓不到，必须 got == baseline。

运行：
    pytest week1_day3/b4_test_sse_parser.py -v
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from b3_sse_parser import parse

CASES = ROOT / "week1_day2" / "cases"

# (文件名, 该 fixture 的事件数基准)
FIXTURES = [
    ("stream_raw.txt", 76),
    ("stream_usage.txt", 58),
    ("stream_nothink.txt", 32),
]


@pytest.mark.parametrize("name,want", FIXTURES)
def test_event_count(name, want):
    """整条流一次喂入：事件数必须等于该 fixture 的基准。"""
    raw = (CASES / name).read_bytes()
    assert len(list(parse([raw]))) == want


@pytest.mark.parametrize("name,want", FIXTURES)
def test_split_at_every_byte(name, want):
    """在每个字节位置切一刀：事件序列必须和整条流完全一致。"""
    raw = (CASES / name).read_bytes()
    baseline = list(parse([raw]))
    assert len(baseline) == want

    # cut 从 1 到 len-1，保证两段都非空，覆盖所有切点
    for cut in range(1, len(raw)):
        got = list(parse([raw[:cut], raw[cut:]]))
        assert got == baseline, f"{name} cut={cut} 输出不一致"


def test_crlf_line_endings():
    r"""CRLF 的行尾 \r 不能进入 value。"""
    raw = b"data: x\r\n\r\n"
    assert list(parse([raw])) == [{"event": None, "data": "x", "id": None}]


def test_multiline_data_joined_with_newline():
    r"""同一帧的多行 data 用 \n 拼接。"""
    chunks = [b'data: {"x":1,\n', b'data: "y":2}\n\n']
    ev = list(parse(chunks))
    assert len(ev) == 1
    assert ev[0]["data"] == '{"x":1,\n"y":2}'
    assert json.loads(ev[0]["data"]) == {"x": 1, "y": 2}


def test_data_prefix_in_the_middle_is_content():
    """没有换行时，第二块里的 data: 是内容，不是字段名。"""
    chunks = [b'data: {"x":1', b'data: ,"y":1}\n\n']
    ev = list(parse(chunks))
    assert len(ev) == 1
    assert ev[0]["data"] == '{"x":1data: ,"y":1}'
    with pytest.raises(json.JSONDecodeError):
        json.loads(ev[0]["data"])


def test_done_split_across_chunks():
    """切在 [DONE] 中间也必须正常终止。"""
    assert list(parse([b"data: [D", b"ONE]\n\n"])) == []
