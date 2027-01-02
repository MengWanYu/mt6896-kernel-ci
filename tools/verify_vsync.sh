#!/usr/bin/env bash
# 上机验收：patch 0055（vsync 软件兜底）的五条判据，一次跑完并给 PASS/FAIL。
#
# 用法： ./verify_vsync.sh [序列号] [采样秒数]
#        默认 SN=$Z8_SN 或 10AE4Y0MDE000BL，采样默认 5 秒
#
# 只读，不改设备状态（会额外写入看门狗观测窗与 stayon，均为运行期开关）。
#
# 判据：
#   1) dmesg 出现 "Z8VSYNC: software vsync fallback started"
#   2) kprobe drm_crtc_handle_vblank 采样窗口内 > 0 次
#   3) disp_mutex / dsi 中断在采样窗口内持续增长
#   4) hwcomposer "failed to waitNextVsync" 不再新增
#   5) SurfaceFlinger 帧号推进
# 最终以「人眼看屏幕」为准（screencap 在 isSecure 显示上恒黑，不能作判据）。

set -u
SN="${1:-${Z8_SN:-10AE4Y0MDE000BL}}"
SECS="${2:-5}"
PASS=0; FAIL=0
ok()   { echo "  PASS  $*"; PASS=$((PASS+1)); }
bad()  { echo "  FAIL  $*"; FAIL=$((FAIL+1)); }
adb_() { timeout 30 adb -s "$SN" "$@"; }

echo "== 目标设备 $SN，采样 ${SECS}s =="
if ! timeout 10 adb devices | tr -d '\r' | grep -q "^$SN[[:space:]]*device$"; then
  echo "!! adb 里没有 $SN（在 fastboot 里拿不到 dmesg）"; exit 2
fi

# 关观测窗 + 保持唤醒，避免 90 s 复位与 suspend 干扰
adb_ shell 'echo 0 > /sys/module/mtk_wdt/parameters/bringup_reboot_sec 2>/dev/null; svc power stayon true 2>/dev/null' >/dev/null 2>&1
adb_ shell 'mount -t debugfs none /sys/kernel/debug 2>/dev/null' >/dev/null 2>&1

echo "-- 1) Z8VSYNC 标记 --"
if adb_ shell 'dmesg' 2>/dev/null | grep -q 'Z8VSYNC: software vsync fallback started'; then
  ok "dmesg 含 Z8VSYNC: software vsync fallback started"
  adb_ shell 'dmesg' 2>/dev/null | grep 'Z8VSYNC' | tail -2 | sed 's/^/        /'
else
  bad "dmesg 里没有 Z8VSYNC 标记（0055 未生效或未走到 vblank_on）"
fi

echo "-- 2) kprobe drm_crtc_handle_vblank（${SECS}s）--"
CNT=$(adb_ shell "cd /sys/kernel/debug/tracing 2>/dev/null; echo 0 > tracing_on; echo > trace; echo 'p:z8vb drm_crtc_handle_vblank' >> kprobe_events 2>/dev/null; echo 1 > events/kprobes/z8vb/enable 2>/dev/null; echo 1 > tracing_on; sleep $SECS; echo 0 > tracing_on; grep -c ' z8vb ' trace; echo '-:z8vb' >> kprobe_events 2>/dev/null" 2>/dev/null | tr -d '\r' | head -1)
CNT=${CNT:-0}
if [ "$CNT" -gt 0 ] 2>/dev/null; then ok "handle_vblank 命中 $CNT 次"; else bad "handle_vblank 0 次"; fi

echo "-- 3) disp_mutex / dsi 中断增长 --"
A=$(adb_ shell 'grep -E "disp_mutex|14017000.dsi" /proc/interrupts' 2>/dev/null | tr -d '\r' | awk '{print $1"="$2}' | paste -sd, -)
sleep "$SECS"
B=$(adb_ shell 'grep -E "disp_mutex|14017000.dsi" /proc/interrupts' 2>/dev/null | tr -d '\r' | awk '{print $1"="$2}' | paste -sd, -)
echo "        t0: $A"
echo "        t${SECS}: $B"
if [ "$A" != "$B" ] && [ -n "$A" ]; then ok "中断在增长"; else bad "中断未增长（管线静止）"; fi

echo "-- 4) hwcomposer waitNextVsync 是否停止新增 --"
C1=$(adb_ logcat -d -b all 2>/dev/null | grep -c 'failed to waitNextVsync')
sleep "$SECS"
C2=$(adb_ logcat -d -b all 2>/dev/null | grep -c 'failed to waitNextVsync')
echo "        t0=$C1  t${SECS}=$C2"
if [ "$C2" = "$C1" ]; then ok "窗口内无新增 waitNextVsync 报错"; else bad "仍在新增 $((C2-C1)) 条"; fi

echo "-- 5) SurfaceFlinger 帧号推进 --"
F1=$(adb_ shell 'dumpsys SurfaceFlinger 2>/dev/null | grep -oE "frame=[0-9]+" | head -1' 2>/dev/null | tr -d '\r')
sleep "$SECS"
F2=$(adb_ shell 'dumpsys SurfaceFlinger 2>/dev/null | grep -oE "frame=[0-9]+" | head -1' 2>/dev/null | tr -d '\r')
echo "        t0=$F1  t${SECS}=$F2"
if [ "$F1" != "$F2" ] && [ -n "$F1" ]; then ok "帧号在推进"; else bad "帧号未推进"; fi

echo "== 结果：PASS=$PASS FAIL=$FAIL =="
echo "提醒：最终以肉眼确认屏幕为准；screencap 在 isSecure 显示上恒为全黑，不能作为判据。"
[ "$FAIL" -eq 0 ]
