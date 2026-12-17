"""对 Z8 板级独有 compatible，逐个查 Linux 7.3 主线 devicetree bindings 是否支持。

用法：
    python3 tools/gap.py <z8-overlay.dts> <xaga dts 目录> <bindings 目录> <输出 md>
"""

import os
import re
import sys
from collections import defaultdict

COMPAT_RE = re.compile(r'compatible\s*=\s*"([^"]*)"')

# Z8 私有栈前缀，主线不可能有，直接归类
VIVO_PREFIX = ("vivo,", "PD2314")


def compats_of_text(text):
    return {m.group(1).strip() for m in COMPAT_RE.finditer(text) if m.group(1).strip()}


def compats_of_dir(path):
    out = set()
    for root, dirs, names in os.walk(path):
        for n in names:
            if n.endswith((".dts", ".dtsi")):
                try:
                    out |= compats_of_text(open(os.path.join(root, n), encoding="utf-8", errors="replace").read())
                except OSError:
                    pass
    return out


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    z8_path, xaga_dir, bindings_dir, out_path = sys.argv[1:5]

    z8 = compats_of_text(open(z8_path, encoding="utf-8", errors="replace").read())
    xaga = compats_of_dir(xaga_dir)
    only_z8 = sorted(z8 - xaga)

    # 把所有 bindings 文本拼一份，做子串检索
    blob = []
    for root, dirs, names in os.walk(bindings_dir):
        for n in names:
            p = os.path.join(root, n)
            try:
                blob.append((os.path.relpath(p, bindings_dir),
                             open(p, encoding="utf-8", errors="replace").read()))
            except OSError:
                pass

    rows = []
    for c in only_z8:
        if any(c.startswith(p) for p in VIVO_PREFIX):
            rows.append((c, "vivo 私有", ""))
            continue
        hits = [name for name, text in blob if c in text]
        if hits:
            rows.append((c, "主线 bindings 有", hits[0]))
        else:
            rows.append((c, "主线无", ""))

    supported = [r for r in rows if r[1] == "主线 bindings 有"]
    absent = [r for r in rows if r[1] == "主线无"]
    private = [r for r in rows if r[1] == "vivo 私有"]

    lines = ["# Z8 板级 compatible 的上游支持情况（Linux 7.3）\n"]
    lines.append(f"- Z8 板级独有 compatible：**{len(only_z8)}**")
    lines.append(f"- **主线 bindings 有：{len(supported)}**")
    lines.append(f"- 主线无：{len(absent)}")
    lines.append(f"- vivo 私有：{len(private)}\n")

    lines.append("## 主线有 bindings（可走上游驱动，只需适配 DT 参数）\n")
    lines.append("| compatible | 对应 binding |")
    lines.append("|---|---|")
    for c, _, f in sorted(supported):
        lines.append(f"| `{c}` | `{f}` |")

    lines.append("\n## 主线没有（需要厂商驱动或自写）\n")
    for c, _, _ in sorted(absent):
        lines.append(f"- `{c}`")

    lines.append("\n## vivo 私有（公开源码不存在，必须替代或禁用）\n")
    for c, _, _ in sorted(private):
        lines.append(f"- `{c}`")

    open(out_path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"written {out_path}: supported={len(supported)} absent={len(absent)} private={len(private)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
