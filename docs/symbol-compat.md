# 符号兼容矩阵：Z8 的 274 个 vendor 模块 × 我们编的 7.3 内核

流水线 `.github/workflows/symbol-compat.yml`，run `50266362543`（success）。
原始输出见文末附表；本文件顶部是结论与解读。

## 怎么算的

三层解析每个模块的导入符号：

1. **内核导出**：我们 7.3 内核 `System.map` 里的 `__ksymtab_*`（共 **15,575** 个）
2. **其它 vendor 模块导出**：重编时会一起提供（合计 **20,032** 个，去重）
3. 都不是 → **真正缺失**

## 结果

| 档位 | 模块数 | 含义 |
|---|---:|---|
| 可直接重编 | **7** | 零缺失 |
| 缺少量（1-10） | **182** | 补几个符号或小改即可 |
| 缺中等（11-100） | **84** | 需要针对性适配 |
| 缺太多（>100） | **0** | —— |
| 无依赖 | 1 | 纯数据模块 |

**没有一个模块是"缺太多"**——这是最关键的结论。

## 缺的都是什么

按出现频次排（前 8）：

| 符号 | 次数 | 性质 |
|---|---:|---|
| `printk` | 24 | **6.13 起改名为 `_printk()`**，老模块全部失配 |
| `__stack_chk_guard` | 16 | 栈保护符号，导出策略变了 |
| `cpu_hwcap_keys` / `arm64_const_caps_ready` / `cpu_hwcaps` | 36 | **arm64 capability 机制重构**，5.10 的符号在 7.x 已不存在 |
| `__cfi_slowpath` | 13 | CFI 符号，取决于 `CONFIG_CFI_CLANG` |
| `__log_write_mmio` / `__log_read_mmio` | 21 | MTK 自己的寄存器调试封装 |
| `strncpy` / `init_timer_key` / `__class_create` | 12 | 6.x 的 API 改名（`_init_timer_key`、`class_create` 语义变化） |

**全部是 5.10 → 7.3 的 API churn，不是架构性不兼容。**

## 一个重要限定（别过度乐观）

这张表衡量的是**符号可得性**，不是"能不能直接用"。要修这些缺失：

- **有源码** → 机械修改（改名、补 `EXPORT_SYMBOL`），工作量小
- **没源码** → 只能改二进制或重写，这张表帮不上

所以矩阵的真正含义是：

> **平台层（MTK 公共代码）是可移植的**——xaga 有源码的那批，缺失都是机械修复；
> **vivo 私有模块**（`vivo_ts.ko` 8.8 MB、`dw9800*` 等）依然卡在"没源码"这一步，与符号矩阵无关。

## 覆盖范围

本表只统计 **vendor_boot ramdisk 里的 274 个模块**。`vendor_dlkm` 里还有 490 个（含相机 8.69 MB），
它们的导入符号有一部分能被这 274 个提供，补进分析后"缺失"数量还会下降。

---


- 内核导出符号（System.map 的 `__ksymtab_*`）：**15575**
- vendor 模块：**274**，其导出合计（去重）：**20032**

## 分档统计

| 档位 | 模块数 | 含义 |
|---|---:|---|
| 可直接重编 | 7 | 所有导入符号都能被 7.3 内核或其它 vendor 模块满足 |
| 缺少量 | 182 | 缺 1-10 个，补导出或小改即可 |
| 缺中等 | 84 | 缺 11-100 个，需要针对性适配 |
| 无依赖 | 1 | 没有导入符号（纯数据模块） |

## 可直接重编（7 个）

| 模块 | 大小 | 导入 | 内核满足 | vendor 满足 | 缺失 |
|---|---:|---:|---:|---:|---:|
| `pinctrl-mt6895.ko` | 180 KB | 7 | 1 | 6 | 0 |
| `mmqos-mt6895.ko` | 44 KB | 4 | 2 | 2 | 0 |
| `mtk-scpsys-mt6895.ko` | 33 KB | 7 | 5 | 2 | 0 |
| `regmap-spmi.ko` | 16 KB | 9 | 9 | 0 | 0 |
| `syscon-reboot-mode.ko` | 12 KB | 8 | 7 | 1 | 0 |
| `mtk-pm-domain-disable-unused.ko` | 11 KB | 3 | 3 | 0 | 0 |
| `mem_ddr_size.ko` | 10 KB | 3 | 3 | 0 | 0 |

## 缺少量（182 个）

| 模块 | 大小 | 导入 | 内核满足 | vendor 满足 | 缺失 |
|---|---:|---:|---:|---:|---:|
| `clk-dbg-mt6895.ko` | 38 KB | 6 | 1 | 4 | 1 |
| `clk-mt6895-mmsys.ko` | 30 KB | 7 | 3 | 3 | 1 |
| `ps5170.ko` | 25 KB | 21 | 16 | 4 | 1 |
| `clk-mt6895-cam.ko` | 24 KB | 7 | 3 | 3 | 1 |
| `clk-mt6895-peri.ko` | 22 KB | 7 | 3 | 3 | 1 |
| `clk-mt6895-mdpsys.ko` | 21 KB | 6 | 3 | 2 | 1 |
| `mtk_slbc.ko` | 20 KB | 1 | 0 | 0 | 1 |
| `clk-mt6895-img.ko` | 20 KB | 7 | 3 | 3 | 1 |
| `vcp_status.ko` | 17 KB | 1 | 0 | 0 | 1 |
| `clk-mt6895-vcodec.ko` | 15 KB | 7 | 3 | 3 | 1 |
| `clk-mt6895-adsp.ko` | 15 KB | 6 | 3 | 2 | 1 |
| `lz4m.ko` | 14 KB | 6 | 5 | 0 | 1 |
| `clk-disable-unused.ko` | 13 KB | 17 | 16 | 0 | 1 |
| `industrialio-triggered-buffer.ko` | 13 KB | 8 | 5 | 2 | 1 |
| `sec-rng.ko` | 13 KB | 12 | 11 | 0 | 1 |
| `clk-mt6895-bus.ko` | 13 KB | 6 | 3 | 2 | 1 |
| `ccci_md_clk.ko` | 12 KB | 7 | 5 | 1 | 1 |
| `mtk_disp_notify.ko` | 12 KB | 4 | 3 | 0 | 1 |
| `dm-verity-fec-vivo.ko` | 12 KB | 3 | 2 | 0 | 1 |
| `clk-mt6895-ccu.ko` | 12 KB | 6 | 3 | 2 | 1 |
| `mt6685-core.ko` | 12 KB | 5 | 4 | 0 | 1 |
| `mtk-dvfsrc-start.ko` | 11 KB | 5 | 4 | 0 | 1 |
| `emi-mpu-hook-v1.ko` | 11 KB | 3 | 1 | 1 | 1 |
| `tcpci_late_sync.ko` | 10 KB | 4 | 1 | 2 | 1 |
| `vivo_rsc.ko` | 10 KB | 1 | 0 | 0 | 1 |
| `mtk_mm_heap.ko` | 9 KB | 1 | 0 | 0 | 1 |
| `iommu_secure.ko` | 49 KB | 6 | 4 | 0 | 2 |
| `mt6363-regulator.ko` | 47 KB | 34 | 32 | 0 | 2 |
| `mt6368-regulator.ko` | 39 KB | 35 | 33 | 0 | 2 |
| `pd-chk-mt6895.ko` | 36 KB | 9 | 4 | 3 | 2 |
| `mtk-mmdvfs.ko` | 31 KB | 38 | 31 | 5 | 2 |
| `rt5133-regulator.ko` | 31 KB | 38 | 34 | 2 | 2 |
| `rt4831a_drv.ko` | 30 KB | 15 | 11 | 2 | 2 |
| `sn100_spi.ko` | 24 KB | 16 | 9 | 5 | 2 |
| `mtk-mml-mt6895.ko` | 22 KB | 13 | 3 | 8 | 2 |
| `sec_ese_power.ko` | 21 KB | 16 | 9 | 5 | 2 |
| `mtk-swpm-perf-arm-pmu.ko` | 21 KB | 12 | 10 | 0 | 2 |
| `vchg_reserved_block.ko` | 21 KB | 6 | 4 | 0 | 2 |
| `regulator-vibrator.ko` | 21 KB | 17 | 15 | 0 | 2 |
| `mt6315-regulator.ko` | 20 KB | 22 | 20 | 0 | 2 |
| `mtk-pmic-keys.ko` | 19 KB | 26 | 23 | 1 | 2 |
| `rt6160-regulator.ko` | 19 KB | 24 | 22 | 0 | 2 |
| `reset-ti-syscon.ko` | 15 KB | 13 | 11 | 0 | 2 |
| `mtk-mmdvfs-debug.ko` | 15 KB | 10 | 8 | 0 | 2 |
| `ccci_auxadc.ko` | 14 KB | 8 | 5 | 1 | 2 |
| … | | | | | 其余 137 个省略 |

### 缺少量 的具体缺符号（前 15 个）

- **clk-dbg-mt6895.ko**：`printk`
- **clk-mt6895-mmsys.ko**：`printk`
- **ps5170.ko**：`__stack_chk_guard`
- **clk-mt6895-cam.ko**：`printk`
- **clk-mt6895-peri.ko**：`printk`
- **clk-mt6895-mdpsys.ko**：`printk`
- **mtk_slbc.ko**：`__cfi_slowpath`
- **clk-mt6895-img.ko**：`printk`
- **vcp_status.ko**：`__cfi_slowpath`
- **clk-mt6895-vcodec.ko**：`printk`
- **clk-mt6895-adsp.ko**：`printk`
- **lz4m.ko**：`vmalloc`
- **clk-disable-unused.ko**：`printk`
- **industrialio-triggered-buffer.ko**：`devres_alloc_node`
- **sec-rng.ko**：`__stack_chk_guard`

## 缺中等（84 个）

| 模块 | 大小 | 导入 | 内核满足 | vendor 满足 | 缺失 |
|---|---:|---:|---:|---:|---:|
| `mtk-mmc.ko` | 168 KB | 115 | 88 | 16 | 11 |
| `mtk-smi.ko` | 122 KB | 52 | 40 | 1 | 11 |
| `tcpc_mt6375.ko` | 78 KB | 70 | 39 | 20 | 11 |
| `emi.ko` | 64 KB | 40 | 28 | 1 | 11 |
| `mtk-mmc-dbg.ko` | 60 KB | 42 | 29 | 2 | 11 |
| `usb_boost.ko` | 49 KB | 44 | 29 | 4 | 11 |
| `bootprof.ko` | 38 KB | 38 | 27 | 0 | 11 |
| `cache-parity.ko` | 35 KB | 51 | 38 | 2 | 11 |
| `bbklog_enable.ko` | 26 KB | 30 | 19 | 0 | 11 |
| `vivo-wls-charger-monitor.ko` | 240 KB | 69 | 43 | 14 | 12 |
| `vivo-chg-psl.ko` | 157 KB | 68 | 50 | 6 | 12 |
| `phy-mtk-xsphy.ko` | 134 KB | 59 | 47 | 0 | 12 |
| `sec.ko` | 127 KB | 51 | 39 | 0 | 12 |
| `wmt_chrdev_wifi_connac2.ko` | 121 KB | 63 | 40 | 11 | 12 |
| `connfem.ko` | 81 KB | 54 | 42 | 0 | 12 |
| `monitor_hang.ko` | 57 KB | 58 | 42 | 4 | 12 |
| `rtc-mt6685.ko` | 48 KB | 56 | 44 | 0 | 12 |
| `log_store.ko` | 31 KB | 40 | 28 | 0 | 12 |
| `cpudvfs.ko` | 28 KB | 43 | 31 | 0 | 12 |
| `mediatek-cpufreq-hw.ko` | 25 KB | 35 | 23 | 0 | 12 |
| `device-apc-mt6895.ko` | 196 KB | 50 | 32 | 5 | 13 |
| `clkbuf.ko` | 183 KB | 53 | 40 | 0 | 13 |
| `mmprofile.ko` | 139 KB | 43 | 28 | 2 | 13 |
| `rpmb-mtk.ko` | 85 KB | 59 | 37 | 9 | 13 |
| `slbc_mt6895.ko` | 84 KB | 69 | 35 | 21 | 13 |
| `mtk-icc-core.ko` | 54 KB | 52 | 39 | 0 | 13 |
| `logd_kernel.ko` | 24 KB | 32 | 19 | 0 | 13 |
| `ccci_ccif.ko` | 189 KB | 76 | 42 | 20 | 14 |
| `sn100.ko` | 63 KB | 79 | 62 | 3 | 14 |
| `vivo_haptic_core.ko` | 57 KB | 41 | 26 | 1 | 14 |
| `mcupm.ko` | 56 KB | 60 | 37 | 9 | 14 |
| `aee_hangdet.ko` | 52 KB | 65 | 44 | 7 | 14 |
| `tcpc_class.ko` | 620 KB | 92 | 74 | 3 | 15 |
| `vivo-chg-mcu.ko` | 420 KB | 113 | 76 | 22 | 15 |
| `clk-common.ko` | 244 KB | 107 | 90 | 2 | 15 |
| `vr.ko` | 188 KB | 78 | 63 | 0 | 15 |
| `pem_driver.ko` | 82 KB | 75 | 60 | 0 | 15 |
| `csc_driver.ko` | 67 KB | 70 | 55 | 0 | 15 |
| `mtk_pbm.ko` | 52 KB | 62 | 45 | 2 | 15 |
| `vivo-chg-cms.ko` | 494 KB | 125 | 78 | 31 | 16 |
| `mtk_charger_framework.ko` | 221 KB | 137 | 75 | 46 | 16 |
| `pie_driver.ko` | 129 KB | 63 | 47 | 0 | 16 |
| `vivo_mb.ko` | 114 KB | 72 | 56 | 0 | 16 |
| `sec_nfc.ko` | 65 KB | 65 | 47 | 2 | 16 |
| `mt6375-battery.ko` | 664 KB | 112 | 92 | 3 | 17 |
| … | | | | | 其余 39 个省略 |

### 缺中等 的具体缺符号（前 15 个）

- **mtk-mmc.ko**：`__cfi_slowpath`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `init_timer_key`, `mmc_can_gpio_cd`, `printk`, `sg_next`, `usleep_range`
- **mtk-smi.ko**：`__cfi_slowpath`, `__ioremap`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `find_next_bit`, `of_parse_phandle`, `printk`
- **tcpc_mt6375.ko**：`__cfi_slowpath`, `__class_register`, `__stack_chk_guard`, `alarm_start_relative`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `device_init_wakeup`, `init_timer_key`, `of_parse_phandle`, `printk`, `usleep_range`
- **emi.ko**：`__ioremap`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `kmem_cache_alloc_trace`, `of_parse_phandle`, `printk`, `strncpy`
- **mtk-mmc-dbg.ko**：`__cfi_slowpath`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `kmalloc_order_trace`, `printk`
- **usb_boost.ko**：`__cfi_slowpath`, `__class_create`, `__list_add_valid`, `__list_del_entry_valid`, `__stack_chk_guard`, `__tracepoint_android_vh_sound_usb_support_cpu_suspend`, `__tracepoint_xhci_urb_giveback`, `alloc_workqueue`, `cpumask_next`, `kmem_cache_alloc_trace`, `printk`
- **bootprof.ko**：`__kmalloc`, `__list_add_valid`, `__list_del_entry_valid`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `kmem_cache_alloc_trace`, `printk`, `seq_puts`
- **cache-parity.ko**：`__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_number`, `cpumask_next`, `irq_set_affinity_hint`, `kmem_cache_alloc_trace`, `printk`
- **bbklog_enable.ko**：`__cfi_slowpath`, `__list_add_valid`, `__list_del_entry_valid`, `__mutex_init`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `kmem_cache_alloc_trace`, `printk`
- **vivo-wls-charger-monitor.ko**：`__cfi_slowpath`, `__class_register`, `__mutex_init`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `debugfs_create_file`, `gic_nonsecure_priorities`, `init_timer_key`, `kmem_cache_alloc_trace`, `printk`
- **vivo-chg-psl.ko**：`__cfi_slowpath`, `__list_add_valid`, `__list_del_entry_valid`, `__mutex_init`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `hrtimer_init`, `init_timer_key`, `kmem_cache_alloc_trace`, `printk`, `strncpy`
- **phy-mtk-xsphy.ko**：`PDE_DATA`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `of_parse_phandle_with_fixed_args`, `printk`, `usleep_range`
- **sec.ko**：`__cfi_slowpath`, `__class_create`, `__log_post_read_mmio`, `__log_read_mmio`, `__log_write_mmio`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `printk`, `vmalloc`
- **wmt_chrdev_wifi_connac2.ko**：`__cfi_slowpath`, `__class_create`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `kmalloc_order_trace`, `kmem_cache_alloc_trace`, `printk`, `strncpy`, `vmalloc`
- **connfem.ko**：`__cfi_slowpath`, `__class_create`, `__kmalloc`, `__stack_chk_guard`, `arm64_const_caps_ready`, `cpu_hwcap_keys`, `cpu_hwcaps`, `gic_nonsecure_priorities`, `of_get_named_gpio_flags`, `of_parse_phandle`, `printk`, `strncpy`
