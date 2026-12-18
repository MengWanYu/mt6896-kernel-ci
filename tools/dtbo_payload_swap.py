"""dtbo 原地 payload 替换：保持 vivo 私有头不变，只换里面的 DTB。

背景：Z8 的 dtbo.img 头部字段语义与 AOSP mkdtimg 不一致（见 docs/device-facts.md 第 7 节），
所以不能自己造头。可行做法是复用原镜像的头，只替换 payload。

实测布局：
    0x00 magic 0xd7b7ab1e（大端）
    0x04 total_size（= 头 + entry 表 + payload）
    0x08 header_size = 32
    0x0c entries_offset
    0x10 entry_count
    0x14 page_size
    0x18 version
    0x20 第一个 entry：size(4) offset(4) id(4) rev(4)，offset 指向 payload
    payload

用法：
    python tools/dtbo_payload_swap.py <原 dtbo.img> <新 dtb> <输出 dtbo.img>
"""

import struct
import sys

PAGE = 4096


def align(n, a=PAGE):
    return (n + a - 1) // a * a


def read_header(b):
    magic = struct.unpack_from(">I", b, 0)[0]
    assert magic == 0xD7B7AB1E, "不是 Z8 的 dtbo（magic 不符）"
    total, hsize, eoff, count, page, ver = struct.unpack_from(">6I", b, 4)
    return dict(total=total, hsize=hsize, eoff=eoff, count=count, page=page, version=ver)


def first_entry(b, h):
    """entry 表位置：实测紧跟 32 字节头（eoff 字段值不可靠，用 hsize）。"""
    base = h["hsize"]
    size, off, dtb_id, rev = struct.unpack_from(">4I", b, base)
    return base, size, off, dtb_id, rev


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    src, newdtb, dst = sys.argv[1], sys.argv[2], sys.argv[3]

    orig = open(src, "rb").read()
    h = read_header(orig)
    base, size, off, dtb_id, rev = first_entry(orig, h)
    print(f"原镜像 {len(orig)} 字节")
    print(f"头: {h}")
    print(f"entry@0x{base:x}: size={size} off={off} id={dtb_id} rev={rev}")

    payload = orig[off: off + size]
    assert payload[:4] == b"\xd0\x0d\xfe\xed", "payload 不是 FDT"
    print(f"原 payload: {len(payload)} 字节（FDT 合法）")

    nd = open(newdtb, "rb").read()
    assert nd[:4] == b"\xd0\x0d\xfe\xed", "新 dtb 不是 FDT"
    print(f"新 payload: {len(nd)} 字节")

    # 复用原头部 + entry 表，替换 payload
    head = bytearray(orig[:off])
    struct.pack_into(">I", head, 4, off + len(nd))     # total_size
    struct.pack_into(">I", head, base, len(nd))        # entry.size
    struct.pack_into(">I", head, base + 4, off)        # entry.offset（保持不变）

    # payload 之后是 vivo 自己的签名块（含 cert1 / vivo-mobile0 证书），原样保留。
    # 注意：它签的是**旧 payload**，改动后必然对不上（见 docs/dtbo-signature.md）。
    trailer = orig[off + size:]
    out = bytearray(head)
    out += nd
    if trailer:
        out += trailer
        print(f"保留 vivo 签名块 {len(trailer)} 字节（签名已与 payload 不符）")
    out += b"\x00" * (align(len(out)) - len(out))
    open(dst, "wb").write(out)
    print(f"写出 {dst}: {len(out)} 字节")

    # 自校验
    chk = open(dst, "rb").read()
    h2 = read_header(chk)
    _, size2, off2, _, _ = first_entry(chk, h2)
    p2 = chk[off2: off2 + size2]
    assert size2 == len(nd), "entry.size 未更新"
    assert h2["total"] == off2 + len(nd), "total_size 未更新"
    assert p2 == nd, "payload 内容不符"
    print(f"自校验通过：payload {len(p2)} 字节与输入一致，total={h2['total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
