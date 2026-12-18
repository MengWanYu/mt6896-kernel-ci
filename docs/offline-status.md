# 离线阶段最终状态（2026-12-18）

这份文档是"不需要真机的工作"的收尾清单。**每一项都带证据（run id / 文件 / 校验值）。**

## 一、四个分区的状态

| 分区 | 产物 | 证据 | 可用性 |
|---|---|---|---|
| `boot.img` | `boot_z8.img` **16,396,288 B** | run `50325907915` 的 artifact `z8-kernel` | ✅ 可刷（AVB 需 `--disable-verification`） |
| `vendor_boot.img` | `vendor_boot_novr.img` **89,243,648 B**（已去 vr.ko） | release `z8-vendor-boot`；DTB 与原镜像逐字节一致 | ✅ 可刷（同上） |
| `vendor_dlkm.img` | `vendor_dlkm_new.img` **273 MB EROFS**（539 个模块） | run `50332088653`；`fsck.erofs` 回读 539 个文件 | ⚠️ **比原分区（46 MB）大 6 倍，装不下** |
| `dtbo.img` | 工具就绪，未产出 | `tools/dtbo_payload_swap.py` roundtrip 与原镜像 sha256 一致 | ⚠️ 签名块会失效，需真机验证是否被校验 |

## 二、驱动侧

| 子系统 | 状态 | 证据 |
|---|---|---|
| 面板 | ✅ 388 条真实 init 序列编进内核 | run `50274596710`；`Image.gz` 14,975,334 B |
| 面板真实时序 | ❌ **离线拿不到** | `display_mode` 600 B 全零（BSS）、`ext_params` 99.9% 为零、DT 里无 timing 属性 |
| 电量计 | ✅ `ti,bq28z610` 走主线，已进最小配置 | `configs/z8_minimal.config` |
| 触摸 | ❌ 未开始 | 需移植 nt36xxx（`vivo_ts.ko` 8.8 MB 是整套框架） |
| 充电 | ❌ 未开始 | 需真机抓寄存器 |
| 相机 | ❌ 未开始 | 计划借 xaga camsys |
| 指纹 | ❌ 未开始 | TEE 签名墙 |

## 三、Root（KernelSU）

**实测结论：用裸 ACK 7.3 树编 `kernelsu.ko` 会挂在 modpost，缺 10 个导出符号**：

```
path_umount, strncpy_from_user_nofault, __arm64_sys_close,
kallsyms_lookup_size_offset, __tracepoint_sys_enter, __tracepoint_sys_exit,
init_mm, __set_fixmap, copy_to_kernel_nofault, dcache_clean_inval_poc
```

详见 [ksu-lkm.md](ksu-lkm.md)。路线：先用 ReSukiSU/SukiSU-Nova 的现成补丁（B），
不行再自己补导出（A）。

## 四、工具与文档

| 工具 | 作用 | 校验 |
|---|---|---|
| `tools/vr_rmvr.py` | 从 vendor_boot 移除任意模块（默认 vr/vklp） | DTB 逐字节一致；模块条目 1459→1457 |
| `tools/repack_boot.py` | 换内核重打 boot.img | 自校验 kernel_size/ramdisk_size |
| `tools/dtbo_payload_swap.py` | 原地替换 dtbo payload | **roundtrip sha256 与原镜像完全一致** |
| `tools/panel_init_extract.py` | 从模块提取 LCM 序列 → C | 388 条，编译通过 |
| `tools/module_census.py` | 模块符号普查 | 274 个模块 / 20,032 导出符号 |
| `tools/module_compat.py` | 符号兼容矩阵 | 274 模块 × 15,575 内核导出 |
| `tools/push_via_api.py` | git 协议不通时用 API 提交 | 已稳定使用 10+ 次 |

## 五、上机前必须注意的三件事

1. **`vendor_dlkm_new.img` 273 MB > 原分区 46 MB** —— 直接刷会失败。
   要么裁模块（只留 Z8 需要的），要么改分区表（不现实）。
   **建议先不刷 vendor_dlkm**，只验证 boot + vendor_boot。
2. **所有镜像都没有 AVB 签名** —— 每次刷都要 `fastboot --disable-verification`。
3. **dtbo 有 vivo 自己的签名块**（`cert1` / `vivo-mobile0`），改了必然失效。

## 六、最小的上机验证路径

```bash
# 1) 备份
fastboot getvar current-slot
fastboot fetch vendor_boot vendor_boot_stock.img
fastboot fetch boot         boot_stock.img
fastboot fetch dtbo         dtbo_stock.img

# 2) 最小风险：只换 vendor_boot（内核和系统都不动）
fastboot --disable-verification flash vendor_boot vendor_boot_novr.img
fastboot reboot

# 3) 若 KSU 能起来 → vr.ko 就是冲突源（SakiSU 的说法在 Z8 上成立）
#    若仍重启 → 抓 ramoops，看是不是 dm-verity-fec-vivo.ko 或别的校验模块
```

详见 [flash-runbook.md](flash-runbook.md)。
