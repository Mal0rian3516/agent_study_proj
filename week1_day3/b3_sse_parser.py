"""B3：实现parse函数，将字节流解析为事件流。
"""

def parse(chunks):
    """chunks: 可迭代的 bytes（线上直接用 resp.iter_bytes()）

    产出 dict：{"event": str | None, "data": str, "id": str | None}

    必须满足：
      - 空行代表一帧结束
      - 多行 data 用 "\n" 拼接
      - ":" 开头的行忽略
      - data == "[DONE]" 时正常终止，不当成普通事件产出
      - 任意字节位置切分后喂进来，事件数不变
    """
    buf = b""           # 字节缓冲：还没凑成整行的字节，跨 chunk 保留
    data = []           # 帧缓冲：本帧所有 data: 的值（可能多行）
    event = None        # 本帧的 event: 字段，派发后清空
    last_id = None      # 最近一次 id: 字段，跨帧保留

    for chunk in chunks:
        buf += chunk
        while True:
            nl = buf.find(b"\n")
            if nl < 0:
                break
            # \n 不会出现在 UTF-8 多字节字符内部，所以整行 decode 一定安全
            raw, buf = buf[:nl], buf[nl + 1:]
            line = raw.rstrip(b"\r").decode("utf-8")

            if line == "":                       # 空行 = 一帧结束
                if data:
                    payload = "\n".join(data)
                    data.clear()
                    ev, event = event, None
                    if payload == "[DONE]":      # 哨兵值，必须在这里短路
                        return
                    yield {"event": ev, "data": payload, "id": last_id}
                else:
                    event = None                 # 只有注释/空帧：清掉 event
                continue

            if line.startswith(":"):             # 注释 / 心跳
                continue

            field, _, value = line.partition(":")  # 只切第一个冒号
            if value.startswith(" "):            # 规范：冒号后只去掉一个空格
                value = value[1:]

            if field == "data":
                data.append(value)
            elif field == "event":
                event = value
            elif field == "id":
                last_id = value

    # EOF：最后一行可能没有 \n。规范说丢弃未完成帧，这里约定 flush。
    if buf:
        line = buf.rstrip(b"\r").decode("utf-8")
        if not line.startswith(":"):
            field, _, value = line.partition(":")
            if value.startswith(" "):
                value = value[1:]
            if field == "data":
                data.append(value)
            elif field == "event":
                event = value
            elif field == "id":
                last_id = value

    if data:
        payload = "\n".join(data)
        if payload == "[DONE]":
            return
        yield {"event": event, "data": payload, "id": last_id}