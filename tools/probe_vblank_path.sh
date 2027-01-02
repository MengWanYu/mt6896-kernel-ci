#!/usr/bin/env bash
# EOF/vblank 路径快照：一次抓全「为什么不出 vsync」所需的所有可读状态。
#
# 用途：在任意 7.3 内核构建上跑一遍，与另一构建（例如 build-out38）的同组数据逐项对比。
# 只读（会挂 kprobe 抓 3 秒计数，随后自行清理）。
#
# 用法： ./probe_vblank_path.sh [序列号] [输出目录]
#
# 依赖 CONFIG_DEVMEM=y（patch 在 configs/z8_minimal.config 里，#106 起生效）。
# 寄存器基址来自 vendor_boot-00.dts：
#   ovl0=0x14002000  rdma0=0x14006000  dsi0=0x14017000  mutex=0x14001000
# 偏移来自 mtk_disp_ovl.c / mtk_disp_rdma.c / mtk_dsi.c：
#   OVL_EN=+0x0C OVL_ROI_SIZE=+0x20 OVL_DATAPATH_CON=+0x24 OVL_INTSTA=+0x08
#   RDMA_INT_STATUS=+0x04 RDMA_GLOBAL_CON=+0x10 RDMA_SIZE_CON_0/1=+0x14/+0x18 RDMA_MEM_START=+0xF00
#   DSI_START=+0x00 DSI_INTEN=+0x08 DSI_INTSTA=+0x0C DSI_TXRX_CTRL=+0x18 DSI_PSCTRL=+0x1C DSI_CMDQ=+0x60

set -u
SN="${1:-${Z8_SN:-10AE4Y0MDE000BL}}"
OUT="${2:-.work/vblank-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT"
adb_() { timeout 30 adb -s "$SN" "$@"; }

echo "== 设备 $SN → $OUT =="
if ! timeout 10 adb devices | tr -d '\r' | grep -q "^$SN[[:space:]]*device$"; then
  echo "!! adb 里没有 $SN"; exit 2
fi
adb_ shell 'echo 0 > /sys/module/mtk_wdt/parameters/bringup_reboot_sec 2>/dev/null; svc power stayon true 2>/dev/null' >/dev/null 2>&1
adb_ shell 'mount -t debugfs none /sys/kernel/debug 2>/dev/null' >/dev/null 2>&1

echo "-- 基本状态 --" | tee "$OUT/summary.txt"
adb_ shell 'uname -r; echo -n "boot_completed="; getprop sys.boot_completed; echo -n "bootanim="; getprop init.svc.bootanim' \
  2>/dev/null | tr -d '\r' | tee -a "$OUT/summary.txt"
adb_ shell 'echo -n "enabled="; cat /sys/class/drm/card0-DSI-1/enabled 2>/dev/null; echo -n " dpms="; cat /sys/class/drm/card0-DSI-1/dpms 2>/dev/null; echo -n " backlight="; cat /sys/class/leds/lcd-backlight/brightness 2>/dev/null' \
  2>/dev/null | tr -d '\r' | tee -a "$OUT/summary.txt"

echo "-- 关键寄存器（devmem）--" | tee -a "$OUT/summary.txt"
for a in 0x14001044 0x1400200c 0x14002020 0x14002024 0x14002008 \
         0x14006004 0x14006010 0x14006014 0x14006018 \
         0x14017000 0x14017008 0x1401700c 0x14017018 0x1401701c; do
  V=$(adb_ shell "devmem $a" 2>/dev/null | tr -d '\r' | head -1)
  printf '  %-12s %s\n' "$a" "${V:-<不可读>}" | tee -a "$OUT/summary.txt"
done

echo "-- 中断两次（5s）--" | tee -a "$OUT/summary.txt"
adb_ shell 'grep -E "disp_mutex|14017000.dsi|mtk_cmdq" /proc/interrupts' 2>/dev/null | tr -d '\r' | tee "$OUT/irq_t0.txt"
sleep 5
adb_ shell 'grep -E "disp_mutex|14017000.dsi|mtk_cmdq" /proc/interrupts' 2>/dev/null | tr -d '\r' | tee "$OUT/irq_t5.txt"
if diff -q "$OUT/irq_t0.txt" "$OUT/irq_t5.txt" >/dev/null 2>&1; then
  echo "  中断在 5s 内未变化（管线静止）" | tee -a "$OUT/summary.txt"
else
  echo "  中断在 5s 内有变化（管线在跑）" | tee -a "$OUT/summary.txt"
fi

echo "-- kprobe 3s 计数 --" | tee -a "$OUT/summary.txt"
adb_ shell 'cd /sys/kernel/debug/tracing 2>/dev/null || exit 0
  echo 0 > tracing_on; echo > trace
  for s in "p:pb1 mtk_drm_crtc_atomic_flush" "p:pb2 drm_crtc_handle_vblank" "p:pb3 cmdq_pkt_flush_async"; do echo "$s" >> kprobe_events 2>/dev/null; done
  for e in pb1 pb2 pb3; do echo 1 > events/kprobes/$e/enable 2>/dev/null; done
  echo 1 > tracing_on; sleep 3; echo 0 > tracing_on
  for e in pb1 pb2 pb3; do printf "%s=" $e; grep -c " $e " trace; done
  for e in pb1 pb2 pb3; do echo "-:$e" >> kprobe_events 2>/dev/null; done' \
  2>/dev/null | tr -d '\r' | tee -a "$OUT/summary.txt"

echo "-- dmesg 关键词（关于 EOF / vblank / GCE）--" | tee -a "$OUT/summary.txt"
adb_ shell 'dmesg' 2>/dev/null | tr -d '\r' > "$OUT/dmesg.txt" || true
for k in 'Z8VSYNC' 'WAIT EVENT:693' 'vblank_on' 'first_enable crtc0' 'esd_check' 'wrapper_ipi' 'status reg'; do
  printf '  %-22s %s\n' "$k" "$(grep -c -- "$k" "$OUT/dmesg.txt" 2>/dev/null || echo 0)" | tee -a "$OUT/summary.txt"
done

echo "== 完成：$OUT/summary.txt =="
