"""解析 xaga XAGR 早期日志环（CONFIG_XAGA_MARKER_WRITER）。

来源：xaga 树 drivers/misc/xaga-marker-writer.c
    PA 0x7ffbf000 / 区 0x10000 / 正文环 @+0x2000 长 0xE000 / magic "XAGR"
    头: u32 magic @+0, u32 cursor @+4, u32 total @+8

expdb 里会长期保留**多份历史副本**（实测一次 dump 里 7 份）。这带来一个真实陷阱：
按文件偏移选、或按 total 选、甚至按构建号 #N 选，都可能选到旧的那份
（N 会因 CI 缓存复用而回退/重复）。所以本工具默认：

  1. 先把**所有**副本连同判据（构建号 / total / 关键特征）列成表；
  2. 再 dump 一份，默认取构建号最大者，但**明确打印选的是哪一份**；
  3. 可以用 --off 0x... 指定副本，或 --grep 只看匹配行。

用法:
    python tools/xagr_parse.py <dump.bin>              # 列表 + dump 最新
    python tools/xagr_parse.py <dump.bin> --list       # 只列表
    python tools/xagr_parse.py <dump.bin> --off 0x7EDF000
    python tools/xagr_parse.py <dump.bin> --grep ufshcd
"""
import re
import struct
import sys

MAGIC = 0x52474158
RING_OFF = 0x2000
RING_SZ = 0xE000
BUILD_RE = re.compile(r"7[.]3[.]0-z8[+] #([0-9]+)")
SHA_RE = re.compile(r"PREEMPT\s+([0-9a-f]{40})")
# 用来判别"这一份是哪个构建"的特征串（新构建出现/消失的标志）
FEATURES = [
    "XAGA-MMINFRA: probe ret=0",
    "Subsys clk get fail -517 (skipped)",
    "early ioremap leak",
]


def ring_bytes(buf: bytes, head_off: int) -> bytes:
    _m, cursor, total = struct.unpack_from("<III", buf, head_off)
    base = head_off + RING_OFF
    data = buf[base:base + RING_SZ]
    if len(data) < RING_SZ:
        data = data + bytes(RING_SZ - len(data))
    if total <= RING_SZ:
        return data[:min(cursor, RING_SZ)]
    c = cursor % RING_SZ
    return data[c:] + data[:c]


def ring_text(buf: bytes, head_off: int) -> str:
    return ring_bytes(buf, head_off).decode("utf-8", "replace")


def find_copies(buf: bytes):
    out, i = [], buf.find(b"XAGR")
    while i >= 0:
        if i % 4 == 0 and i + 12 <= len(buf):
            magic, cursor, total = struct.unpack_from("<III", buf, i)
            # cursor 有两种语义，实测都出现过：
            #   a) 环内写位置（<= RING_SZ）—— 旧格式
            #   b) 单调递增的字节计数（实测 1.7M~22M）—— 2027-01-02 的构建
            # 早期只按 a) 校验（cursor <= RING_SZ*4），于是 b) 的副本全被判成
            # "没找到 XAGR 头"，把仅存的两份崩溃现场当成没有日志。这里放宽到
            # 32 位全范围，取位置统一用 cursor % RING_SZ（对 a) 恒等）。
            if magic == MAGIC and 0 <= cursor <= 0xFFFFFFFF and total < (1 << 26):
                out.append((i, cursor, total))
        i = buf.find(b"XAGR", i + 1)
    return out


def describe(buf: bytes, off: int, cursor: int, total: int) -> str:
    txt = ring_text(buf, off)
    m = BUILD_RE.search(txt)
    bn = f"#{m.group(1)}" if m else "#?"
    # CI 对每个补丁做 git commit 后再编，所以 banner 里这 40 位 = 该次构建的
    # 补丁集 + 构建时刻的指纹（不可复算），是区分"哪一次烧机"的唯一稳定线索。
    s = SHA_RE.search(txt)
    sh = s.group(1)[:7] if s else "?"
    feat = "".join("1" if f in txt else "0" for f in FEATURES)
    return (f"@0x{off:<9X} total={total:<7d} build={bn:<5s} sha={sh:<7s} "
            f"feat[{feat}] ufshcd={txt.count('ufshcd')}")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    buf = open(path, "rb").read()
    copies = find_copies(buf)
    if not copies:
        print("没找到 XAGR 头。")
        return 1

    print(f"文件 {len(buf)} B，共 {len(copies)} 份副本")
    print("特征位顺序: " + " | ".join(FEATURES))
    for off, cursor, total in copies:
        print("  " + describe(buf, off, cursor, total))

    if "--list" in sys.argv:
        return 0

    want = None
    if "--off" in sys.argv:
        want = int(sys.argv[sys.argv.index("--off") + 1], 0)
    if want is None:
        scored = []
        for off, cursor, total in copies:
            m = BUILD_RE.search(ring_text(buf, off))
            scored.append((int(m.group(1)) if m else -1, off, cursor, total))
        scored.sort()
        _bn, want, cursor, total = scored[-1]
        print(f"\n（默认取构建号最大的一份；如判断有误请用 --off 指定）")
    else:
        cursor, total = next((c, t) for o, c, t in copies if o == want)

    print(f"===== dump @0x{want:X} cursor={cursor} total={total} =====")
    lines = ring_text(buf, want).splitlines()
    pat = None
    if "--grep" in sys.argv:
        pat = re.compile(sys.argv[sys.argv.index("--grep") + 1])
    for ln in lines:
        if not ln.strip(" ."):
            continue
        if pat and not pat.search(ln):
            continue
        print(ln)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
