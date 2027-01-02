#!/usr/bin/env bash
# 一轮上机取证：把"预言"变成可复算的读数。
#
# 用法：tools/verify_z8_state.sh [--tag r85]
#
# 设计原则（见 AGENTS §2 与 docs/PROTOCOL.md）：
#   - 只读，不改任何寄存器/分区；
#   - 每条读数都带"期望"，方便与人眼/历史值对照；
#   - debugfs 在 Android 起来后会被卸载，所以先 mount。
#
# 输出为纯文本，直接贴进 Issue 评论。
set -u

TAG="ad-hoc"
[ "${1:-}" = "--tag" ] && TAG="${2:-ad-hoc}"

ADB="${ADB:-adb}"
say() { printf '%s\n' "$*"; }
hdr() { printf '\n===== %s =====\n' "$*"; }

say "## Z8 取证 [$TAG]  $(date -u +%Y-%m-%dT%H:%M:%SZ)"
say "设备：$($ADB shell getprop ro.product.device 2>/dev/null | tr -d '\r')"
say "内核：$($ADB shell uname -v 2>/dev/null | tr -d '\r')"
say "boot_completed：$($ADB shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')"

hdr "1) /dev/mem 边界（CONFIG_STRICT_DEVMEM 预言）"
say "-- RAM 页 0x40000000（预言：EPERM / 失败）"
$ADB shell 'devmem 0x40000000' 2>&1 | tr -d '\r' | sed 's/^/   /'
say "-- MMIO DSI 0x14017000（预言：成功出值）"
$ADB shell 'devmem 0x14017000' 2>&1 | tr -d '\r' | sed 's/^/   /'
say "-- MMIO mutex 0x14001000（预言：成功出值）"
$ADB shell 'devmem 0x14001000' 2>&1 | tr -d '\r' | sed 's/^/   /'

hdr "2) SPI 主控（CONFIG_SPI_MT65XX 预言）"
say "-- /sys/class/spi_master/"
$ADB shell 'ls /sys/class/spi_master/ 2>&1' | tr -d '\r' | sed 's/^/   /'
say "-- /sys/bus/spi/devices/"
$ADB shell 'ls /sys/bus/spi/devices/ 2>&1' | tr -d '\r' | sed 's/^/   /'
say "-- dmesg 里 spi 相关（前 15 行）"
$ADB shell 'dmesg | grep -iE "spi-mt65xx|11012000|spi_mt65xx|vts_device|novatek|NVT" | head -15' 2>&1 | tr -d '\r' | sed 's/^/   /'

hdr "3) 触摸设备（本轮预期：仍无，驱动未启用）"
$ADB shell 'cat /proc/bus/input/devices | grep -E "^N:|^H:|^B: EV" | head -20' 2>&1 | tr -d '\r' | sed 's/^/   /'

hdr "4) 显示健康（基线：underflow=0）"
say "-- RDMA0 underflow 计数（取 dmesg 最后一次）"
$ADB shell 'dmesg | grep -c "RDMA0: underflow"' 2>&1 | tr -d '\r' | sed 's/^/   dmesg 命中行数: /'
say "-- 三条中断 1 秒增量"
$ADB shell 'a=$(grep -E "disp_mutex|disp_rdma|14017000.dsi" /proc/interrupts | awk "{s+=\$2} END{print s}"); sleep 1; b=$(grep -E "disp_mutex|disp_rdma|14017000.dsi" /proc/interrupts | awk "{s+=\$2} END{print s}"); echo "before=$a after=$b delta=$((b-a))"' 2>&1 | tr -d '\r' | sed 's/^/   /'

hdr "5) 内存损坏特征（#29：预言全为 0）"
for pat in 'Bad page map' 'rcu_do_batch' 'Bad swap file' 'usercopy:'; do
  n=$($ADB shell "dmesg | grep -c '$pat'" 2>/dev/null | tr -d '\r')
  say "   $pat = ${n:-?}"
done

hdr "6) debugfs 快照（需要时手工深挖）"
$ADB shell 'mount -t debugfs none /sys/kernel/debug 2>/dev/null; ls /sys/kernel/debug/dri/0/ 2>/dev/null | head -5' | tr -d '\r' | sed 's/^/   /'

say ""
say "## 完 [$TAG]"
