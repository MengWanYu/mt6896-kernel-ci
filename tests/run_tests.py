#!/usr/bin/env python3
"""判据工具的回归测试（不需要设备、不需要真实 dump）。

为什么要有：`xagr_copies.py` / `xagr_verdict.py` 曾在"环形缓冲回绕"上给出误导结果
（把"日志被覆盖"报成"功能回退"），而当时没有任何测试能发现。

规矩（见同目录 README）：
  - 期望值**手写**，不由被测工具生成；
  - 用例自己构造最小的合成 ring，不依赖 128 MB 的真实 dump。

用法：python tests/run_tests.py     （返回码 0 = 全过）
"""
import io
import os
import struct
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), "tools")
sys.path.insert(0, TOOLS)

import xagr_copies  # noqa: E402
import xagr_verdict  # noqa: E402

MAGIC = 0x52474158  # "XAGR"
HEAD_OFF = 0x1000
RING_SZ = xagr_copies.RING_SZ

failures = []


def check(name, got, want):
    if got == want:
        print("  PASS " + name)
    else:
        print("  FAIL " + name)
        print("        got  = %r" % (got,))
        print("        want = %r" % (want,))
        failures.append(name)


def build_dump(text=None, total=0, cursor=0, body_fill=None):
    """构造最小 dump：HEAD_OFF 处放 XAGR 头，正文环在 HEAD_OFF+RING_OFF。"""
    size = HEAD_OFF + xagr_copies.RING_OFF + RING_SZ + 0x1000
    buf = bytearray(size)
    struct.pack_into("<III", buf, HEAD_OFF, MAGIC, cursor, total)
    base = HEAD_OFF + xagr_copies.RING_OFF
    if body_fill is not None:
        for i in range(RING_SZ):
            buf[base + i] = body_fill(i)
    if text:
        buf[base:base + len(text)] = text
    return bytes(buf)


def write_tmp(buf):
    fd, path = tempfile.mkstemp(suffix=".bin")
    with os.fdopen(fd, "wb") as f:
        f.write(buf)
    return path


def run_verdict(path):
    argv_bak = sys.argv[:]
    sys.argv = ["xagr_verdict.py", path]
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            xagr_verdict.main()
    finally:
        sys.argv = argv_bak
    return out.getvalue()


def main():
    print("== 1) ring_text：未回绕时正文就是 body[:total] ==")
    buf = build_dump(b"HELLO" + bytes([10]), total=6, cursor=6)
    check("no-wrap text", xagr_copies.ring_text(buf, HEAD_OFF, 6, 6), "HELLO" + chr(10))

    print("== 2) ring_text：回绕后逻辑起点是 body[cursor] ==")
    buf = build_dump(total=RING_SZ + 10, cursor=10, body_fill=lambda i: 65 + i % 26)
    txt = xagr_copies.ring_text(buf, HEAD_OFF, 10, RING_SZ + 10)
    check("wrap first char", txt[0], chr(65 + 10))
    check("wrap length", len(txt), RING_SZ)

    print("== 3) find_copies：能从合成 dump 里找到唯一副本并读出 total ==")
    path = write_tmp(build_dump(b"X", total=2, cursor=2))
    try:
        cs = xagr_copies.find_copies(open(path, "rb").read())
        check("copies count", len(cs), 1)
        check("copies total", cs[0][2], 2)
    finally:
        os.unlink(path)

    print("== 4) verdict：三级全过（未回绕）==")
    ok_text = (
        "mtk-scpsys-mt6895 1c001000.power-controller: XAGA-SCPSYS: registered 40 power domains\n"
        "ufshcd-mtk 112b0000.ufshci: probe start\n"
        "scsi host0: ufshcd\n"
        "init: /dev/block/by-name/system mounted\n"
    ).encode()
    path = write_tmp(build_dump(ok_text, total=len(ok_text), cursor=len(ok_text)))
    try:
        text = run_verdict(path)
        l12 = [ln for ln in text.splitlines() if ln.strip().startswith(("\u2460", "\u2461"))]
        l3 = [ln for ln in text.splitlines() if ln.strip().startswith("\u2462")]
        check("①② 均为 PASS", all("PASS" in ln for ln in l12) and len(l12) == 2, True)
        check("③ 为 PASS", bool(l3) and "PASS" in l3[0], True)
    finally:
        os.unlink(path)

    print("== 5) verdict：回绕时必须判 SKIP，而不是 FAIL ==")
    late = "init: /dev/block/by-name/system mounted\n".encode()
    buf = build_dump(late, total=RING_SZ * 2, cursor=len(late))
    path = write_tmp(buf)
    try:
        text = run_verdict(path)
        check("出现 SKIP", "SKIP" in text, True)
        l12 = [ln for ln in text.splitlines() if ln.strip().startswith(("\u2460", "\u2461"))]
        check("①② 不含 FAIL", any("FAIL" in ln for ln in l12), False)
    finally:
        os.unlink(path)

    print("== 6) telemetry：位图与事件环解码 ==")
    import xagr_telemetry as tm
    buf = bytearray(build_dump(None, total=0, cursor=0))
    # magic/ver/seq/uts
    struct.pack_into("<I", buf, HEAD_OFF + tm.OFF_TM_MAGIC, tm.TM_MAGIC)
    struct.pack_into("<I", buf, HEAD_OFF + tm.OFF_TM_VER, 1)
    struct.pack_into("<I", buf, HEAD_OFF + tm.OFF_TM_SEQ, 7)
    uts = b"7.3.0-z8+"
    buf[HEAD_OFF + tm.OFF_TM_UTS: HEAD_OFF + tm.OFF_TM_UTS + len(uts)] = uts
    # 里程碑：置 bit0(KERNEL_LATE) 与 bit3(UFS_SCSI)
    bit0_3 = (1 << 0) | (1 << 3)
    struct.pack_into("<II", buf, HEAD_OFF + tm.OFF_MILE_LO, bit0_3, 0)
    # 两条事件
    struct.pack_into("<I", buf, HEAD_OFF + tm.OFF_EV_HEAD, 2)
    struct.pack_into("<IIII", buf, HEAD_OFF + tm.OFF_EV + 0 * tm.EV_SZ, 0x11, 0x22, 0, 0)
    struct.pack_into("<IIII", buf, HEAD_OFF + tm.OFF_EV + 1 * tm.EV_SZ, 0x33, 0x44, 1, 0)
    dec = tm.decode(bytes(buf), HEAD_OFF)
    check("telemetry ver", dec["ver"], 1)
    check("telemetry boot_seq", dec["seq"], 7)
    check("telemetry uts", dec["uts"], "7.3.0-z8+")
    check("telemetry bits", dec["bits"], bit0_3)
    check("telemetry events", dec["events"], [(0x11, 0x22, 0), (0x33, 0x44, 1)])

    print("== 7) xagr_parse：cursor 是单调字节计数时也必须认（2027-01-02 的真实格式）==")
    import xagr_parse as xp

    check("RING_SZ 两处一致", xp.RING_SZ, RING_SZ)
    pos = 0x1234 % RING_SZ
    big = RING_SZ * 137 + pos           # 单调计数，远大于旧校验上限 RING_SZ*4
    buf = build_dump(total=big + RING_SZ, cursor=big,
                     body_fill=lambda i: 0x41 if i == pos else 0x2E)
    # 期望值手写：旧校验只看 RING_SZ*4，这类副本会被整份丢掉（曾经因此把
    # 仅存的两份崩溃现场当成"没有日志"）。
    check("单调 cursor 也能找到副本", len(xp.find_copies(buf)), 1)
    rb = xp.ring_bytes(buf, HEAD_OFF)
    check("环起点 = cursor % RING_SZ", rb[0], 0x41)
    check("环长度 = RING_SZ", len(rb), RING_SZ)

    # 老格式（cursor 本身就是环内位置）语义不能变
    buf2 = build_dump(total=RING_SZ + 10, cursor=10, body_fill=lambda i: 65 + i % 26)
    check("老格式环首字符", chr(xp.ring_bytes(buf2, HEAD_OFF)[0]), chr(65 + 10))

    # total 仍要挡住明显不是环的随机内存，避免把数据段当现场
    buf3 = bytearray(build_dump(b"X", total=2, cursor=2))
    struct.pack_into("<III", buf3, HEAD_OFF, xp.MAGIC, 2, 1 << 26)
    check("total 越界被拒绝", len(xp.find_copies(bytes(buf3))), 0)

    print()
    if failures:
        print("!! %d 个用例未通过: %s" % (len(failures), ", ".join(failures)))
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
