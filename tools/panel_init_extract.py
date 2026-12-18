"""从 vivo 的面板模块里提取 MTK LCM 初始化序列表，转成主线 DRM 可用的 C 代码。

实测格式（三个数组都严格按 201 字节步长切分）：
    struct { u8 count; u8 para[200]; }
其中 para[0] 是 DCS 命令码，para[1..count-1] 是参数。

用法：
    python tools/panel_init_extract.py <ko> <out.h>
"""

import struct
import sys

# 符号表里读到的 (st_value, st_size)
ARRAYS = {
    "init_setting_fhd_120hz": (0x4aaa6, 78189),
    "lcm_suspend_setting": (0x4a5f0, 1206),
    "cmd_set_fps_90hz": (0x4a2c8, 804),
    "cmd_set_fps_60hz": (0x4a2c8 + 804, 804),
}
STRIDE = 201
DATA_OFF = 0x40          # .data 在文件里的偏移


def parse(blob):
    out = []
    for i in range(0, len(blob) - STRIDE + 1, STRIDE):
        e = blob[i:i + STRIDE]
        n = e[0]
        if n == 0:
            continue
        payload = e[1:1 + n]
        out.append(payload)
    return out


def emit(name, cmds, out_lines):
    out_lines.append(f"/* {name}: {len(cmds)} 条命令 */")
    out_lines.append(f"static const u8 {name}[][64] = {{")
    # 用 [len][data...] 的形式，len 已知，编译期定长 64 够用
    for p in cmds:
        if len(p) > 64:
            continue
        body = ", ".join(f"0x{b:02x}" for b in p)
        pad = ", ".join(["0"] * (64 - len(p)))
        out_lines.append(f"\t{{{body}{',' if pad else ''}{pad}}},")
    out_lines.append("};")
    out_lines.append("")


def main():
    ko, out = sys.argv[1], sys.argv[2]
    b = open(ko, "rb").read()
    lines = [
        "/* 自动生成：从 panel_hx_nt36672c_vdo_pd2314.ko 提取的 MTK LCM 序列 */",
        "/* 每条命令格式：[DCS cmd, param...]，用长度前缀的定长 64 字节数组存放 */",
        "",
    ]
    total = 0
    for name, (off, size) in ARRAYS.items():
        blob = b[DATA_OFF + off: DATA_OFF + off + size]
        cmds = parse(blob)
        total += len(cmds)
        emit(name, cmds, lines)
        print(f"{name}: {len(cmds)} 条")
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"写出 {out}，共 {total} 条命令")


if __name__ == "__main__":
    main()
