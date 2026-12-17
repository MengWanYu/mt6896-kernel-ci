"""按 compatible 字符串对比 Z8 实机 overlay 与 xaga 7.3 板级 DTS。

用法：
    python3 tools/compat_diff.py <z8-overlay.dts> <xaga dts 目录> <输出 md>
"""

import os
import re
import sys
from collections import defaultdict

COMPAT_RE = re.compile(r'compatible\s*=\s*"([^"]*)"')


def compats_of_text(text):
    out = set()
    for m in COMPAT_RE.finditer(text):
        val = m.group(1).strip()
        if val:
            out.add(val)
    return out


def vendor_of(comp):
    return comp.split(",")[0] if "," in comp else "(无厂商前缀)"


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    z8_path, xaga_dir, out_path = sys.argv[1], sys.argv[2], sys.argv[3]

    z8 = compats_of_text(open(z8_path, encoding="utf-8", errors="replace").read())

    xaga = defaultdict(set)
    files = 0
    for root, dirs, names in os.walk(xaga_dir):
        for n in names:
            if not n.endswith((".dts", ".dtsi")):
                continue
            files += 1
            p = os.path.join(root, n)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for c in compats_of_text(text):
                xaga[c].add(os.path.basename(p))

    common = sorted(z8 & set(xaga))
    z8_only = sorted(z8 - set(xaga))

    lines = ["# compatible 级对比：Z8 实机 vs xaga 7.3 板级 DTS\n"]
    lines.append(f"- xaga 板级 DTS 文件：{files} 个")
    lines.append(f"- Z8 overlay 的 compatible（拆分后）：**{len(z8)}**")
    lines.append(f"- xaga 板级 DTS 的 compatible（拆分后）：**{len(xaga)}**")
    lines.append(f"- **两边都有：{len(common)}**")
    lines.append(f"- **仅 Z8 有：{len(z8_only)}**\n")

    lines.append("## 两边都有（xaga 树里已有对应节点/驱动，照搬后核对硬件型号）\n")
    by_vendor = defaultdict(list)
    for c in common:
        by_vendor[vendor_of(c)].append(c)
    for v in sorted(by_vendor):
        lines.append(f"### {v}")
        for c in by_vendor[v]:
            lines.append(f"- `{c}` — xaga: {', '.join(sorted(xaga[c])[:2])}")
        lines.append("")

    lines.append("## 仅 Z8 有（**这些是真正要处理的：找上游或自写**）\n")
    by_vendor = defaultdict(list)
    for c in z8_only:
        by_vendor[vendor_of(c)].append(c)
    for v in sorted(by_vendor):
        lines.append(f"### {v}（{len(by_vendor[v])} 个）")
        for c in by_vendor[v]:
            lines.append(f"- `{c}`")
        lines.append("")

    open(out_path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"written {out_path}: common={len(common)} z8_only={len(z8_only)} xaga_total={len(xaga)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
