#!/usr/bin/env bash
# 黑屏现场一次性取证：把「还没崩、但屏黑」的那段时间能拿到的证据全抓下来。
#
# 背景（见 docs/FIXLOG.md R39/R44）：
#   设备起来后大约 77 s 就停止记录日志，随后 TOPRGU 硬复位（LK 侧
#   `[RGU] rst from: kernel` + `BR_WDT_BY_PASS_PWK`）。硬复位不写内核日志，
#   所以必须趁设备活着立刻抓，晚了就什么都没有。
#
# 已知的黑屏证据链（本工具重点抓这三条 + 兜底项）：
#   leds_mtk ... Error notifier_call_chain error
#   [DISP][E][PQ] led_brightness_changed_event_to_pq: failed to get crtc!
#   [DISP][E][IRQ] RDMA0: underflow! cnt=0
#
# 用法：
#   ./black_screen_probe.sh [序列号] [输出目录]
#   默认序列号取 Z8_SN，默认输出到 .work/black-<时间戳>/
#
# 只读：不写任何分区，不改设备状态。

set -u
SN="${1:-${Z8_SN:-10AE4Y0MDE000BL}}"
OUT="${2:-.work/black-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"

say() { echo "== $*"; }
adb_() { timeout 25 adb -s "$SN" "$@"; }

say "目标设备 $SN，输出 $OUT"

# 1) 在线了吗
if ! timeout 10 adb devices | tr -d '\r' | grep -q "^$SN[[:space:]]*device$"; then
  echo "!! adb 里没有 $SN，先确认设备在 Android（fastboot 里拿不到 dmesg）"
  exit 2
fi

say "内核对齐信息"
adb_ shell 'uname -r; cat /proc/version' 2>&1 | tr -d '\r' | tee "$OUT/uname.txt" | head -3
adb_ shell 'getprop ro.boot.verifiedbootstate; getprop ro.boot.mode; getprop sys.boot_completed' \
  2>&1 | tr -d '\r' | tee "$OUT/boot_props.txt"

say "dmesg（内核对 kmsg 有 dmesg_restrict 时需要 root）"
adb_ shell dmesg > "$OUT/dmesg.txt" 2>/dev/null || true
SZ=$(stat -c %s "$OUT/dmesg.txt" 2>/dev/null || echo 0)
echo "  dmesg 大小 = $SZ 字节"
if [ "$SZ" = "0" ]; then
  echo "  !! 空：多半是 dmesg_restrict。补丁 0044 开了 adb shell root，试试："
  echo "     adb -s $SN shell 'su 0 dmesg' 或 adb root"
fi

say "黑屏证据链计数"
if [ "$SZ" != "0" ]; then
  for k in \
    'Error notifier_call_chain error' \
    'failed to get crtc' \
    'RDMA0: underflow' \
    'RDMA0: pix(' \
    'mtk_drm_crtc_analysis' \
    'mtk_drm_crtc_dump' \
    'invalid pixel format' \
    'atomic core check failed' \
    'Z8WDT: keepalive armed' \
    'mtk_wdt: early window closed' \
    'WAIT EVENT:693' \
    'Kernel panic' \
    'Unable to handle' \
    'EMI' ; do
    printf '  %-34s %s\n' "$k" "$(grep -c -- "$k" "$OUT/dmesg.txt" 2>/dev/null || echo 0)"
  done
  say "Z8DIAG 行（我们自己的探针）"
  grep -a 'Z8DIAG' "$OUT/dmesg.txt" | tail -12 | tee "$OUT/z8diag_tail.txt"
fi

say "SurfaceFlinger / display 状态"
adb_ shell dumpsys SurfaceFlinger --display-id 2>&1 | tr -d '\r' | head -20 | tee "$OUT/sf_display.txt"
adb_ shell dumpsys display 2>&1 | tr -d '\r' | head -40 | tee "$OUT/display_dump.txt"

say "HWC / 合成类型（logcat）"
adb_ logcat -d -b all 2>/dev/null | tr -d '\r' \
  | grep -iE 'hwcomposer|composition|EGL_BAD|gralloc|mali|atomic' \
  | tail -60 | tee "$OUT/logcat_hwc.txt"

say "截屏（有内容 = 合成层正常，只是没送屏）"
adb_ shell screencap -p /sdcard/z8_black_probe.png 2>/dev/null || true
timeout 60 adb -s "$SN" pull /sdcard/z8_black_probe.png "$OUT/screen.png" 2>&1 | tail -1
adb_ shell rm -f /sdcard/z8_black_probe.png 2>/dev/null || true

say "完成：$OUT"
ls -la "$OUT" | tail -12
