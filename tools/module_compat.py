"""符号兼容矩阵：Z8 的 vendor 模块 × 我们编出的 7.3 内核导出符号。

三层解析导入符号：
  1. 内核导出（System.map 里的 __ksymtab_<name>）
  2. 其它 vendor 模块的导出（重编时会一起提供）
  3. 都没有 → 真正缺失

用法：
    python tools/module_compat.py <z8-module-symbols.json.gz> <System.map> <out.md>
"""

import gzip
import json
import os
import re
import sys
from collections import defaultdict

DATA_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "..", "data", "z8-module-symbols.json.gz")


def load_modules(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        raw = json.load(f)
    return {base: dict(size=m["size"], exp=set(m["exp"]), imp=set(m["imp"]))
            for base, m in raw.items()}


def kernel_exports(system_map_path):
    """从 System.map 里抽出内核导出符号名（__ksymtab_ / __ksymtab_gpl_ 前缀）。"""
    exp = set()
    pat = re.compile(r"^[0-9a-fA-F]+\s+\S\s+__ksymtab_(?:gpl_)?(.+)$")
    with open(system_map_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = pat.match(line.strip())
            if m:
                name = m.group(1)
                if name != "strings":
                    exp.add(name)
    return exp


def main():
    data_path = sys.argv[1] if len(sys.argv) > 1 else DATA_DEFAULT
    sysmap = sys.argv[2]
    out = sys.argv[3]

    kexp = kernel_exports(sysmap)
    mods = load_modules(data_path)
    vendor_exp = set()
    for m in mods.values():
        vendor_exp |= m["exp"]

    print(f"内核导出符号: {len(kexp)}")
    print(f"vendor 模块: {len(mods)}，导出符号合计(去重): {len(vendor_exp)}")

    rows = []
    for name, m in mods.items():
        imp = m["imp"]
        by_kernel = imp & kexp
        remaining = imp - kexp
        by_vendor = remaining & vendor_exp
        missing = remaining - vendor_exp
        rows.append(dict(name=name, size=m["size"], total=len(imp),
                         kernel=len(by_kernel), vendor=len(by_vendor),
                         missing=sorted(missing)))

    def tier(r):
        if r["total"] == 0:
            return "无依赖"
        if not r["missing"]:
            return "可直接重编"
        if len(r["missing"]) <= 10:
            return "缺少量"
        if len(r["missing"]) <= 100:
            return "缺中等"
        return "缺太多"

    for r in rows:
        r["tier"] = tier(r)

    stat = defaultdict(int)
    for r in rows:
        stat[r["tier"]] += 1

    meaning = {
        "可直接重编": "所有导入符号都能被 7.3 内核或其它 vendor 模块满足",
        "缺少量": "缺 1-10 个，补导出或小改即可",
        "缺中等": "缺 11-100 个，需要针对性适配",
        "缺太多": "缺 >100 个，基本要重写或放弃",
        "无依赖": "没有导入符号（纯数据模块）",
    }

    lines = ["# 符号兼容矩阵：Z8 vendor 模块 × 我们编的 7.3 内核\n"]
    lines.append(f"- 内核导出符号（System.map 的 `__ksymtab_*`）：**{len(kexp)}**")
    lines.append(f"- vendor 模块：**{len(mods)}**，其导出合计（去重）：**{len(vendor_exp)}**\n")
    lines.append("## 分档统计\n")
    lines.append("| 档位 | 模块数 | 含义 |")
    lines.append("|---|---:|---|")
    for k in ["可直接重编", "缺少量", "缺中等", "缺太多", "无依赖"]:
        if stat.get(k):
            lines.append(f"| {k} | {stat[k]} | {meaning[k]} |")

    for k in ["可直接重编", "缺少量", "缺中等", "缺太多"]:
        sel = sorted([r for r in rows if r["tier"] == k],
                     key=lambda r: (len(r["missing"]), -r["size"]))
        if not sel:
            continue
        lines.append(f"\n## {k}（{len(sel)} 个）\n")
        lines.append("| 模块 | 大小 | 导入 | 内核满足 | vendor 满足 | 缺失 |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for r in sel[:45]:
            lines.append(f"| `{r['name']}` | {r['size']/1024:.0f} KB | {r['total']} | "
                         f"{r['kernel']} | {r['vendor']} | {len(r['missing'])} |")
        if len(sel) > 45:
            lines.append(f"| … | | | | | 其余 {len(sel)-45} 个省略 |")

        if k in ("缺少量", "缺中等"):
            lines.append(f"\n### {k} 的具体缺符号（前 15 个）\n")
            for r in sel[:15]:
                miss = ", ".join(f"`{s}`" for s in r["missing"][:12])
                more = f" …共 {len(r['missing'])}" if len(r["missing"]) > 12 else ""
                lines.append(f"- **{r['name']}**：{miss}{more}")

    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("报告:", out)
    for k, v in stat.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
