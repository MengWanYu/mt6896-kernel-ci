#!/usr/bin/env python3
"""改写 Android boot.img 头里的 cmdline（v3/v4 头，cmdline 在 offset 44，长 1536）。

只动头部那 1536 字节，**不碰 kernel / ramdisk / 签名段**，所以不会改变镜像可用性。
头部 v3/v4 没有校验和，原地改是安全的。

用法：
    python tools/set_boot_cmdline.py <in.img> <out.img> "<cmdline 字符串>"
    python tools/set_boot_cmdline.py <img> --print        # 只读，打印当前 cmdline

例：
    python tools/set_boot_cmdline.py build-out101/boot_z8.img \\
        build-out101/boot_z8_fnb1.img "androidboot.force_normal_boot=1"
"""
import struct
import sys

CMDLINE_OFF = 44
CMDLINE_LEN = 1536


def read_cmdline(b):
    if b[:8] != b"ANDROID!":
        raise SystemExit("不是 Android boot 镜像（magic=%r）" % b[:8])
    ver = struct.unpack_from("<I", b, 40)[0]
    if ver < 3:
        raise SystemExit("只支持 v3/v4 头（当前 ver=%d）" % ver)
    return b[CMDLINE_OFF:CMDLINE_OFF + CMDLINE_LEN].split(b"\x00")[0].decode("latin1")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src = sys.argv[1]
    b = bytearray(open(src, "rb").read())
    if sys.argv[2] == "--print":
        print(repr(read_cmdline(b)))
        return 0
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    out, cmd = sys.argv[2], sys.argv[3]
    raw = cmd.encode("latin1")
    if len(raw) >= CMDLINE_LEN:
        raise SystemExit("cmdline 太长（%d ≥ %d）" % (len(raw), CMDLINE_LEN))
    old = read_cmdline(b)
    b[CMDLINE_OFF:CMDLINE_OFF + CMDLINE_LEN] = raw + bytes(CMDLINE_LEN - len(raw))
    open(out, "wb").write(bytes(b))
    print("旧 cmdline: %r" % old)
    print("新 cmdline: %r" % read_cmdline(b))
    print("已写出 %s（%d B，只改了 header offset %d..%d）"
          % (out, len(b), CMDLINE_OFF, CMDLINE_OFF + CMDLINE_LEN))
    return 0


if __name__ == "__main__":
    sys.exit(main())
