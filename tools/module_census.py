"""从 vendor_ramdisk.cpio 里普查全部 .ko：提取 + 符号统计。

输出：
  - 每个模块：大小、导出符号数、导入符号数、.modinfo alias
  - 汇总表按类别分组
"""

import io
import os
import re
import struct
import sys
from collections import defaultdict

CPIO = r"C:/Users/Administrator/Desktop/linux-kernel/z8-dump/vendor_ramdisk.cpio"
OUTDIR = r"C:/Users/Administrator/Desktop/linux-kernel/z8-dump/all-modules"
REPORT = r"C:/Users/Administrator/Desktop/linux-kernel/mt6896-kernel-ci/docs/module-symbol-census.md"


def cpio_entries(data):
    pos = 0
    while pos + 110 <= len(data):
        if data[pos:pos + 6] != b"070701":
            break
        h = lambda o: int(data[pos + o:pos + o + 8], 16)
        size, namesize = h(54), h(94)
        name = data[pos + 110:pos + 110 + namesize - 1].decode("utf-8", "replace")
        body_start = (pos + 110 + namesize + 3) & ~3
        yield name, data[body_start:body_start + size]
        pos = (body_start + size + 3) & ~3
        if name == "TRAILER!!!":
            break


def elf_symbols(b):
    """返回 (导出符号列表, 导入符号列表, modinfo alias)"""
    shoff = struct.unpack_from("<Q", b, 0x28)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", b, 0x3a)
    shs = []
    for i in range(shnum):
        o = shoff + i * shentsize
        nameoff, typ = struct.unpack_from("<II", b, o)
        off = struct.unpack_from("<Q", b, o + 24)[0]
        size = struct.unpack_from("<Q", b, o + 32)[0]
        link = struct.unpack_from("<I", b, o + 40)[0]
        shs.append(dict(nameoff=nameoff, typ=typ, off=off, size=size, link=link))
    stroff = shs[shstrndx]["off"]
    def secname(x):
        e = b.index(b"\0", stroff + x); return b[stroff + x:e].decode()

    symtab = next((s for s in shs if s["typ"] == 2), None)
    if not symtab:
        return [], [], ""
    str_off = shs[symtab["link"]]["off"]
    def sname(x):
        if x == 0: return ""
        e = b.index(b"\0", str_off + x); return b[str_off + x:e].decode()

    exported, imported = [], []
    for o in range(symtab["off"], symtab["off"] + symtab["size"], 24):
        st_name, st_info, _, st_shndx = struct.unpack_from("<IBBH", b, o)
        name = sname(st_name)
        if not name:
            continue
        if st_shndx == 0:          # UND
            imported.append(name)
        elif (st_info >> 4) == 1:  # GLOBAL
            exported.append(name)

    alias = ""
    modinfo = next((s for s in shs if secname(s["nameoff"]) == ".modinfo"), None)
    if modinfo:
        raw = b[modinfo["off"]:modinfo["off"] + modinfo["size"]].split(b"\0")
        for line in raw:
            if line.startswith(b"alias="):
                v = line[6:].decode("utf-8", "replace").strip()
                if v.startswith("of:"):
                    # of:N<name>T<type>C<compatible>
                    m = re.match(r"of:N[^T]*T[^C]*C(.+)$", v)
                    alias = m.group(1) if m else v
                    break
    return exported, imported, alias


CATS = [
    ("camera", ("cam", "isp", "imgsys", "seninf", "dpe", "mraw", "fdvt", "imgsensor")),
    ("display", ("panel", "disp", "drm", "lcm", "backlight")),
    ("touch/input", ("touch", "ts", "input", "key", "hall")),
    ("charging/power", ("charg", "batt", "fg", "fuel", "pmic", "power", "sc85", "dw9", "bq2", "ktd")),
    ("vibrator/haptic", ("aw86", "vib", "haptic", "lra")),
    ("audio", ("audio", "adsp", "snd", "codec", "soc-", "aw87")),
    ("connectivity", ("wlan", "bt", "conn", "wifi", "gps", "fm")),
    ("storage", ("ufs", "mmc", "sd", "scsi", "blk")),
    ("usb", ("usb", "typec", "pd", "c2k", "xhci")),
    ("modem/ccci", ("ccci", "md", "modem", "c2k")),
    ("security/tee", ("gz", "tee", "tz", "atf", "sec")),
    ("thermal/perf", ("thermal", "cool", "dvfs", "cpufreq", "emi", "met", "fpsgo")),
    ("sensor", ("sensor", "acc", "gyro", "als", "mag")),
]


def categorize(name):
    low = name.lower()
    for cat, keys in CATS:
        if any(k in low for k in keys):
            return cat
    return "other"


def main():
    data = open(CPIO, "rb").read()
    os.makedirs(OUTDIR, exist_ok=True)

    seen = set()
    mods = []
    for name, body in cpio_entries(data):
        base = os.path.basename(name)
        if not base.endswith(".ko") or base in seen:
            continue
        seen.add(base)
        if body[:4] != b"\x7fELF":
            continue
        try:
            exp, imp, alias = elf_symbols(body)
        except Exception:
            exp, imp, alias = [], [], ""
        mods.append(dict(name=base, size=len(body), exp=exp, imp=imp, alias=alias, cat=categorize(base)))

    mods.sort(key=lambda m: -m["size"])
    total = sum(m["size"] for m in mods)
    all_exp = set()
    for m in mods:
        all_exp |= set(m["exp"])

    lines = ["# Z8 vendor 模块符号普查\n"]
    lines.append(f"- 模块数：**{len(mods)}**，合计 **{total/1024/1024:.1f} MB**")
    lines.append(f"- 导出符号（去重）：**{len(all_exp)}**\n")

    bycat = defaultdict(list)
    for m in mods:
        bycat[m["cat"]].append(m)
    lines.append("## 按类别\n")
    lines.append("| 类别 | 模块数 | 体积 | 导出符号 |")
    lines.append("|---|---:|---:|---:|")
    for cat, _ in CATS:
        ms = bycat.get(cat, [])
        if not ms:
            continue
        lines.append(f"| {cat} | {len(ms)} | {sum(x['size'] for x in ms)/1024/1024:.1f} MB | {len(set().union(*[set(x['exp']) for x in ms]))} |")
    ms = bycat.get("other", [])
    if ms:
        lines.append(f"| other | {len(ms)} | {sum(x['size'] for x in ms)/1024/1024:.1f} MB | {len(set().union(*[set(x['exp']) for x in ms]))} |")

    lines.append("\n## 最大的 30 个模块\n")
    lines.append("| 模块 | 大小 | 导出 | 导入 | DT alias |")
    lines.append("|---|---:|---:|---:|---|")
    for m in mods[:30]:
        lines.append(f"| `{m['name']}` | {m['size']/1024:.0f} KB | {len(m['exp'])} | {len(m['imp'])} | {m['alias']} |")

    lines.append("\n## 有 DT alias 的模块（能被设备树匹配的驱动）\n")
    for m in sorted(mods, key=lambda x: x["name"]):
        if m["alias"]:
            lines.append(f"- `{m['name']}` → `{m['alias']}`")

    open(REPORT, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print(f"模块 {len(mods)} 个，{total/1024/1024:.1f} MB，导出符号去重 {len(all_exp)}")
    print("报告:", REPORT)
    for cat, _ in CATS:
        ms = bycat.get(cat, [])
        if ms:
            print(f"  {cat:16s} {len(ms):3d} 个  {sum(x['size'] for x in ms)/1024/1024:6.1f} MB")


if __name__ == "__main__":
    main()
