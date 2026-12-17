"""对比 Z8 实机 dtbo 反编译结果 与 xaga 7.3 树的板级 DTS，产出节点级映射表。

用法：
    python3 tools/board_diff.py <z8-overlay.dts> <xaga dts 目录> <输出 md>

节点名按「去掉 @地址后的 basename」比较，忽略 fragment/__overlay__ 包装。
"""

import os
import re
import sys
from collections import defaultdict

NODE_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_,+\-\.]*)\s*(@[0-9a-fA-F,]+)?\s*\{")
SKIP = {"__overlay__", "__symbols__", "__fixups__", "__local_fixups__"}


def nodes_of_text(text):
    """返回该 DTS 文本里出现过的节点 basename 集合（含 fragment 内的真实节点）。"""
    out = set()
    for line in text.splitlines():
        line = line.split("//")[0]
        m = NODE_RE.match(line)
        if not m:
            continue
        name = m.group(1)
        if name in SKIP or name.startswith("fragment@"):
            continue
        out.add(name)
    return out


def nodes_of_dir(path):
    acc = defaultdict(set)          # basename -> 所在文件
    files = 0
    for root, dirs, names in os.walk(path):
        for n in names:
            if not n.endswith((".dts", ".dtsi")):
                continue
            files += 1
            p = os.path.join(root, n)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for node in nodes_of_text(text):
                acc[node].add(os.path.relpath(p, path))
    return acc, files



COMPAT_RE = re.compile(r'compatible\s*=\s*"([^"]+)"')


def compats_of_text(text):
    out = set()
    for m in COMPAT_RE.finditer(text):
        out.add(m.group(1))
    return out


def compats_of_dir(path):
    acc = defaultdict(set)
    for root, dirs, names in os.walk(path):
        for n in names:
            if not n.endswith((".dts", ".dtsi")):
                continue
            p = os.path.join(root, n)
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for c in compats_of_text(text):
                acc[c].add(os.path.relpath(p, path))
    return acc


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    z8_path, xaga_dir, out_path = sys.argv[1], sys.argv[2], sys.argv[3]

    z8_nodes = nodes_of_text(open(z8_path, encoding="utf-8", errors="replace").read())
    xaga_nodes, files = nodes_of_dir(xaga_dir)

    common = sorted(z8_nodes & set(xaga_nodes))
    z8_only = sorted(z8_nodes - set(xaga_nodes))
    xaga_only = sorted(set(xaga_nodes) - z8_nodes)

    lines = []
    lines.append("# Z8 板级节点 vs xaga 7.3 板级 DTS\n")
    lines.append(f"- Z8 overlay 里的节点：**{len(z8_nodes)}**")
    lines.append(f"- xaga 板级 DTS 目录：{files} 个文件，**{len(xaga_nodes)}** 个节点")
    lines.append(f"- 两边同名：**{len(common)}**")
    lines.append(f"- 仅 Z8 有：**{len(z8_only)}**")
    lines.append(f"- 仅 xaga 有：**{len(xaga_only)}**\n")

    lines.append("## 两边同名（大概率可照搬，需核对外设型号）\n")
    for n in common:
        where = ", ".join(sorted(xaga_nodes[n])[:2])
        lines.append(f"- `{n}` — xaga: `{where}`")

    lines.append("\n## 仅 Z8 有（必须重写或移植）\n")
    for n in z8_only:
        lines.append(f"- `{n}`")

    lines.append("\n## 仅 xaga 有（Z8 不需要，可整段删掉）\n")
    for n in xaga_only[:200]:
        where = ", ".join(sorted(xaga_nodes[n])[:1])
        lines.append(f"- `{n}` — `{where}`")
    if len(xaga_only) > 200:
        lines.append(f"- …（其余 {len(xaga_only) - 200} 个省略）")

    open(out_path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"written {out_path}: common={len(common)} z8_only={len(z8_only)} xaga_only={len(xaga_only)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
