"""把 vivo 的 490 个模块名映射到 xaga 7.3 树里的驱动源码路径。

用法：
    python tools/map_drivers.py <module-inventory.txt> <xaga.tree> [输出 md]

xaga.tree 由 `git -C <repo> ls-tree -r HEAD` 生成，每行 "mode type sha<TAB>path"。
"""

import os
import re
import sys
from collections import defaultdict

# 模块名 -> 可能的源码文件名（去掉 .ko，做模糊匹配）
NOISE = re.compile(r"^(mt|mtk)[-_]", re.I)


def norm(name: str) -> str:
    base = name.replace(".ko", "")
    base = re.sub(r"_mt\d{4}.*$", "", base)      # mali_kbase_mt6895_r38 -> mali_kbase
    base = re.sub(r"[-_.]?(mt\d{4}(-\w+)?|\d{4})$", "", base)
    return base.lower()


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    inv_path, tree_path = sys.argv[1], sys.argv[2]
    out_path = sys.argv[3] if len(sys.argv) > 3 else None

    modules = []
    for line in open(inv_path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split()[0]
        modules.append(os.path.basename(p))

    # 建索引：源码文件名(去扩展名) -> 路径列表
    src_by_stem = defaultdict(list)
    for line in open(tree_path, encoding="utf-8", errors="replace"):
        path = line.rstrip("\n").split("\t", 1)[-1]
        if not path.endswith((".c", ".h", "Kconfig", "Makefile")):
            continue
        stem = os.path.splitext(os.path.basename(path))[0].lower()
        src_by_stem[stem].append(path)

    exact, fuzzy, missing = [], [], []
    for mod in modules:
        stem = mod.replace(".ko", "").lower()
        if stem in src_by_stem:
            exact.append((mod, src_by_stem[stem]))
            continue
        n = norm(mod)
        cands = []
        if n:
            for s, paths in src_by_stem.items():
                if len(n) >= 4 and (n in s or s in n):
                    cands.extend(paths)
        if cands:
            fuzzy.append((mod, sorted(set(cands))[:4]))
        else:
            missing.append(mod)

    lines = []
    lines.append("# vivo 模块 -> xaga 7.3 源码映射\n")
    lines.append(f"- vivo 模块总数：**{len(modules)}**")
    lines.append(f"- 在 xaga 树里直接命中同名源文件：**{len(exact)}**")
    lines.append(f"- 模糊命中：**{len(fuzzy)}**")
    lines.append(f"- 完全找不到：**{len(missing)}**\n")

    lines.append("## 直接命中（平台层可直接复用）\n")
    for mod, paths in sorted(exact):
        lines.append(f"- `{mod}` -> {', '.join('`'+p+'`' for p in paths[:3])}")

    lines.append("\n## 模糊命中（需人工确认）\n")
    for mod, paths in sorted(fuzzy):
        lines.append(f"- `{mod}` -> {', '.join('`'+p+'`' for p in paths[:3])}")

    lines.append("\n## 未命中（可能 vivo 私有，需重写或找上游）\n")
    for mod in sorted(missing):
        lines.append(f"- `{mod}`")

    text = "\n".join(lines) + "\n"
    if out_path:
        open(out_path, "w", encoding="utf-8", newline="\n").write(text)
        print(f"written {out_path}")
    else:
        print(text)
    print(f"exact={len(exact)} fuzzy={len(fuzzy)} missing={len(missing)} / {len(modules)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
