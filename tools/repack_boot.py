"""重打包 Android boot.img（v3/v4 头），只替换内核，保留原 ramdisk / cmdline。

用法：
    python tools/repack_boot.py <stock_boot.img> <Image.gz> <out_boot.img>

支持的头部版本：0-4（本项目用的是 v4）。
"""

import struct
import sys

PAGE = 4096


def align(n, a=PAGE):
    return (n + a - 1) // a * a


def parse(b):
    assert b[:8] == b"ANDROID!", "不是 Android boot image"
    ver = struct.unpack_from("<I", b, 40)[0]
    info = dict(version=ver)
    if ver in (0, 1, 2):
        info.update(
            kernel_size=struct.unpack_from("<I", b, 8)[0],
            kernel_addr=struct.unpack_from("<I", b, 12)[0],
            ramdisk_size=struct.unpack_from("<I", b, 16)[0],
            ramdisk_addr=struct.unpack_from("<I", b, 20)[0],
            second_size=struct.unpack_from("<I", b, 24)[0],
            second_addr=struct.unpack_from("<I", b, 28)[0],
            tags_addr=struct.unpack_from("<I", b, 32)[0],
            page_size=struct.unpack_from("<I", b, 36)[0],
            os_version=struct.unpack_from("<I", b, 44)[0],
            header_size=1632,
        )
    else:
        info.update(
            kernel_size=struct.unpack_from("<I", b, 8)[0],
            ramdisk_size=struct.unpack_from("<I", b, 12)[0],
            os_version=struct.unpack_from("<I", b, 16)[0],
            header_size=struct.unpack_from("<I", b, 20)[0],
        )
        info["signature_size"] = struct.unpack_from("<I", b, 1580)[0] if ver >= 4 else 0
    return info


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    stock, newkernel, out = sys.argv[1], sys.argv[2], sys.argv[3]

    b = open(stock, "rb").read()
    info = parse(b)
    print("原 boot.img:", len(b), "字节", info)
    assert info["version"] >= 3, "只支持 v3/v4"

    hsize = info["header_size"]
    page = PAGE
    koff = align(hsize, page)
    kernel = b[koff: koff + info["kernel_size"]]
    roff = koff + align(info["kernel_size"], page)
    ramdisk = b[roff: roff + info["ramdisk_size"]]

    nk = open(newkernel, "rb").read()
    print(f"原内核 {len(kernel)} 字节 → 新内核 {len(nk)} 字节")
    print(f"ramdisk {len(ramdisk)} 字节（保持原样）")

    header = bytearray(b[:hsize])
    struct.pack_into("<I", header, 8, len(nk))       # kernel_size
    if info["version"] >= 4:
        struct.pack_into("<I", header, 1580, 0)      # 清掉签名（原签名已失效）

    outbuf = bytearray(header)
    outbuf += b"\x00" * (align(len(outbuf), page) - len(outbuf))
    outbuf += nk
    outbuf += b"\x00" * (align(len(outbuf), page) - len(outbuf))
    outbuf += ramdisk
    outbuf += b"\x00" * (align(len(outbuf), page) - len(outbuf))

    open(out, "wb").write(outbuf)
    print(f"写出 {out}: {len(outbuf)} 字节")

    chk = parse(open(out, "rb").read())
    print("自校验:", chk)
    assert chk["kernel_size"] == len(nk), "kernel_size 未更新"
    assert chk["ramdisk_size"] == len(ramdisk), "ramdisk_size 变了"
    print("自校验通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
