"""离线 rmvr：从 vendor_boot.img 里彻底移除 vr.ko（及 vklp.ko）。

依据 SakiSU 文档（XingChenRS/SakiSU  docs/vivo.md）：
vivo 的 vendor init 会预加载 vr.ko，与 KernelSU 冲突；冷移除路径是在 vendor_boot
的 ramdisk 里删掉 vr.ko 并清理模块索引里的引用。

用法：
    python tools/vr_rmvr.py <vendor_boot.img> <out.img>

流程：
    解析 v4 头 → 解 lz4 legacy ramdisk → cpio 过滤 → 重打包 cpio → 重新 lz4 legacy
    → 回填 vendor_boot 头（更新 vendor_ramdisk_size）→ 输出并自校验
"""

import os
import struct
import sys

import lz4.block

DROP = ("vr.ko", "vklp.ko")
DROP_REFS = ("vr.ko", "vklp.ko")
INDEX_FILES = ("modules.load", "modules.load.recovery", "modules.dep",
               "modules.softmod", "modules.softdep", "modules.alias", "modules.order")

PAD = b"\x00"


def align(n, a):
    return (n + a - 1) // a * a


def pad_to(buf, a=4):
    rem = align(len(buf), a) - len(buf)
    if rem:
        buf += PAD * rem


# ---------- cpio ----------

def cpio_iter(data):
    pos = 0
    while pos + 110 <= len(data):
        if data[pos:pos + 6] != b"070701":
            break
        hdr = data[pos:pos + 110]

        def f(i):
            return int(hdr[6 + i * 8: 6 + (i + 1) * 8], 16)

        filesize, namesize = f(6), f(11)
        name = data[pos + 110: pos + 110 + namesize - 1].decode("utf-8", "replace")
        body_start = align(pos + 110 + namesize, 4)
        body = data[body_start: body_start + filesize]
        yield hdr, name, body
        pos = align(body_start + filesize, 4)
        if name == "TRAILER!!!":
            break


def cpio_header(hdr, filesize):
    b = bytearray(hdr)
    b[6 + 6 * 8: 6 + 7 * 8] = b"%08x" % filesize
    return bytes(b)


def filter_index(body):
    out = []
    for line in body.decode("utf-8", "replace").splitlines(keepends=True):
        low = line.lower()
        if any(d in low for d in DROP_REFS):
            continue
        out.append(line)
    return "".join(out).encode("utf-8")


# ---------- vendor_boot ----------

def parse_header(b):
    return dict(
        page=struct.unpack_from("<I", b, 12)[0],
        vrd_size=struct.unpack_from("<I", b, 24)[0],
        hsize=struct.unpack_from("<I", b, 2096)[0],
        dtb_size=struct.unpack_from("<I", b, 2100)[0],
        table_size=struct.unpack_from("<I", b, 2112)[0],
        bootconfig_size=struct.unpack_from("<I", b, 2124)[0],
    )


def lz4_legacy_decompress(buf):
    assert buf[:4] == b"\x02\x21\x4c\x18", "ramdisk 不是 lz4 legacy"
    pos, out = 4, []
    while pos + 4 <= len(buf):
        size = struct.unpack_from("<I", buf, pos)[0]
        if size == 0 or pos + 4 + size > len(buf):
            break
        out.append(lz4.block.decompress(buf[pos + 4: pos + 4 + size], uncompressed_size=8 << 20))
        pos += 4 + size
    return b"".join(out), len(out)


def lz4_legacy_compress(data, chunk=8 << 20):
    comp = bytearray(b"\x02\x21\x4c\x18")
    for i in range(0, len(data), chunk):
        blk = lz4.block.compress(data[i:i + chunk], store_size=False,
                                 mode="high_compression", compression=9)
        comp += struct.pack("<I", len(blk)) + blk
    return bytes(comp)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]

    extra = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--drop=")]
    if extra:
        global DROP
        DROP = tuple(DROP) + tuple(x.strip() for x in extra[0].split(",") if x.strip())
        print("扩展删除名单:", DROP)

    img = open(src, "rb").read()
    h = parse_header(img)
    page = h["page"]
    print(f"原镜像 {len(img)} 字节，头 {h}")

    rd_off = align(h["hsize"], page)
    ramdisk = img[rd_off: rd_off + h["vrd_size"]]
    dtb_off = rd_off + align(h["vrd_size"], page)
    dtb = img[dtb_off: dtb_off + h["dtb_size"]]
    # 原始镜像里 dtb 之后还有 vbmeta（AVB）。改动后签名必然失效，
    # 默认保留这段原始字节，让整体布局更接近原镜像；--no-tail 可丢弃。
    tail_start = align(dtb_off + h["dtb_size"], page)
    tail = img[tail_start:] if "--keep-tail" in sys.argv else b""
    if tail:
        print(f"保留尾部 {len(tail)} 字节（含 vbmeta，签名已因改动失效）")
    else:
        print("不保留 AVB 尾部（签名反正会失效，刷机时用 --disable-verification）")

    cpio, blocks = lz4_legacy_decompress(ramdisk)
    print(f"ramdisk {len(ramdisk)} 字节（{blocks} 块 LZ4）→ cpio {len(cpio)} 字节")

    kept, dropped, rewritten = 0, [], []
    new = bytearray()
    for hdr, name, body in cpio_iter(cpio):
        base = os.path.basename(name)
        if base in DROP:
            dropped.append(name)
            continue
        if base in INDEX_FILES:
            nb = filter_index(body)
            if nb != body:
                rewritten.append((name, len(body), len(nb)))
                new += cpio_header(hdr, len(nb)) + name.encode() + b"\x00"
                pad_to(new)
                new += nb
                pad_to(new)
                kept += 1
                continue
        new += hdr + name.encode() + b"\x00"
        pad_to(new)
        new += body
        pad_to(new)
        kept += 1

    print(f"删除 {len(dropped)} 个：{dropped}")
    for n, a, b in rewritten:
        print(f"  改写 {n}: {a} → {b} 字节")
    print(f"保留 {kept} 条目，新 cpio {len(new)} 字节")

    comp = lz4_legacy_compress(bytes(new))
    print(f"重新压缩 {len(comp)} 字节（原 {len(ramdisk)}）")

    header = bytearray(img[: align(h["hsize"], page)])
    struct.pack_into("<I", header, 24, len(comp))
    out = bytearray(header)
    out += comp
    pad_to(out, page)
    out += dtb
    pad_to(out, page)
    if tail:
        out += tail
    open(dst, "wb").write(out)
    print(f"写出 {dst}: {len(out)} 字节（原 {len(img)}）")

    # ---- 自校验 ----
    chk = open(dst, "rb").read()
    c = parse_header(chk)
    assert c["vrd_size"] == len(comp), f"头部尺寸未更新: {c['vrd_size']} != {len(comp)}"
    assert c["dtb_size"] == h["dtb_size"], "dtb 尺寸变了"
    ram2 = chk[align(c["hsize"], c["page"]):][: c["vrd_size"]]
    cpio2, _ = lz4_legacy_decompress(ram2)
    names = [n for _, n, _ in cpio_iter(cpio2)]
    assert not any(os.path.basename(n) in DROP for n in names), "vr.ko 仍在镜像里"
    # 关键文件内容抽查
    modload = [b for _, n, b in cpio_iter(cpio2) if n.endswith("5.10-gki/modules.load")][0]
    assert b"vr.ko" not in modload, "modules.load 里仍有 vr.ko"
    print(f"自校验通过：条目 {len(names)}，modules.load 已无 vr.ko（{len(modload)} 字节）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
