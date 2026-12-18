# 上机测试 Runbook（Z8 + 7.3 内核）

这份文档是"明天插上手机要做的事"的清单。**在每个需要真机的步骤前，这里都已经把离线能准备的做完。**

## 0. 当前四件套状态

| 分区 | 内容 | 状态 |
|---|---|---|
| `boot.img` | 7.3 内核 + stock ramdisk | ✅ 已自动化：`z8-build` 里用 `tools/repack_boot.py` 把新内核与 stock ramdisk 合成 `boot_z8.img` |
| `vendor_boot.img` | vendor ramdisk（**已移除 vr.ko**）+ DTB | ✅ **已生成并上传**：release `z8-vendor-boot` 里的 `vendor_boot_novr.img`（89,243,648 B，自校验通过） |
| `vendor_dlkm.img` | 厂商模块 | ⏳ 已能编 539 个模块（xaga 配置），但参数是 xaga 的，**不能直接用** |
| `dtbo.img` | 板级 overlay | ⏳ DTS 已就绪（与实机逐字节一致），打包工具未做 |

## 1. 刷机前必做（离线可准备的都已准备）

```bash
# 记录 slot
fastboot getvar current-slot

# 备份原分区（务必！）
fastboot fetch boot            boot_stock.img
fastboot fetch vendor_boot     vendor_boot_stock.img
fastboot fetch dtbo            dtbo_stock.img
# vendor_dlkm 也可用同一方式取
```

⚠️ **`vr.ko` 的移除会让 AVB 失效**，所以接下来每次刷都要带 `--disable-verification`：

```bash
fastboot --disable-verity --disable-verification flash vbmeta vbmeta_stock.img
```

（`vbmeta_stock.img` 需要从分区包里取，或用 `avbtool make_vbmeta_image --flags 2` 生成一个空壳。）

## 2. 刷机顺序（每步之后先看是否有反应，再进下一步）

| 步骤 | 命令 | 期望 |
|---|---|---|
| 1 | `fastboot --disable-verification flash vendor_boot vendor_boot_novr.img` | 成功，无 AVB 报错 |
| 2 | `fastboot reboot` | 能进系统（此时还是 5.10 内核 + 无 vr.ko） |
| 3 | 确认 KSU | `adb shell su -v` 或看 KSU Manager 是否正常 |
| 4 | 若第 2 步失败 | 立刻 `fastboot flash vendor_boot vendor_boot_stock.img` 回滚 |

**第 1-3 步是最小风险实验**：只换 vendor_boot，内核不动。如果 KSU 能起来，说明 `vr.ko` 就是冲突源——这是对 SakiSU 文档的直接验证。

## 3. 然后是内核（风险更高）

| 步骤 | 命令 | 期望 |
|---|---|---|
| 5 | `fastboot flash boot boot_z8_7.3.img` | 成功 |
| 6 | `fastboot reboot` | 看到开机 logo / 内核日志 |
| 7 | 抓日志 | `adb shell dmesg`（若能起来）或 ramoops |

**99% 会卡在某个点**——这是正常的，因为 vendor_dlkm 还是 5.10 的模块（vermagic 不匹配）。此时能拿到的价值是：**内核有没有跑起来**（哪怕只到 early boot）。

## 4. 需要重点观察的信号

| 现象 | 含义 | 下一步 |
|---|---|---|
| 只到 logo 就重启 | 很可能是 vendor 模块加载失败 | 看 ramoops 的 `last_kmsg` |
| 黑屏但能 adb | 内核起来了、显示没通 | 抓 `dmesg | grep -i dsi/panel` |
| 完全无反应 | 内核没起来 | 检查 boot.img 结构、cmdline |
| 起来但触摸/充电全废 | 预期内（HAL 不匹配） | 进入 Phase 2 |

## 5. KSU 相关：其它可能冲突的模块

从 `modules.load` 里挑出来的"可能与 root 检测/校验相关"的模块，供上机时逐个试：

| 模块 | 为什么可疑 |
|---|---|
| ~~`vr.ko`~~ | **已移除** |
| `vivo_board_info_detect.ko` | 机型/板级信息检测，常被用于拒绝非官方环境 |
| `dm-verity-fec-vivo.ko` | vivo 定制的 dm-verity，校验失败会导致重启 |
| `monitor_hang.ko` / `aee_hangdet.ko` | 卡死检测，会在早期重启 |
| `bbklog_enable.ko` | BBK 日志开关，可能校验日志完整性 |
| `vivo_fmea.ko` / `vivo_rsc.ko` | vivo 的失效分析/资源统计，可能上报异常 |

**建议做法**：先只移除 `vr.ko`（当前镜像），如果仍重启，再逐个从 `modules.load` 里注释掉试验。
工具 `tools/vr_rmvr.py` 的 `DROP` 列表可扩展成任意模块名。

## 6. 回滚清单

```bash
fastboot flash boot        boot_stock.img
fastboot flash vendor_boot vendor_boot_stock.img
fastboot flash dtbo        dtbo_stock.img
fastboot flash vbmeta      vbmeta_stock.img
```

## 7. 上机时要给我的信息（按优先级）

1. **能不能进系统**（哪怕只到 logo）
2. `ramoops` / `pstore` 里的 `last_kmsg`（无限重启场景下唯一线索）
3. `adb shell "zcat /proc/config.gz"`（如果 5.10 状态下能 adb）
4. `adb shell dmesg | head -200`
5. `adb shell "ls -R /vendor/lib64/hw /vendor/bin/hw"`（HAL 清单）

第 1 条决定后面所有路线；第 2 条决定"为什么失败"。

## 8. 现成的产物在哪

| 产物 | 位置 |
|---|---|
| `vendor_boot_novr.img`（已去 vr.ko） | release **`z8-vendor-boot`** |
| `boot_z8.img`（7.3 内核 + stock ramdisk） | `z8-build` run `50325907915` 的 artifact `z8-kernel` 里，**16,396,288 字节** |
| stock `boot.img` / `vendor_dlkm.img` | release **`z8-images`** |
| 工具 | `tools/repack_boot.py`、`tools/vr_rmvr.py` |

## 9. 本轮离线工作完成情况（2026-12-18）

| 工作 | 状态 |
|---|---|
| 查 SakiSU 文档、确认 vr.ko 的作用 | ✅ |
| 写 `tools/vr_rmvr.py`（离线 rmvr，支持 `--drop` 任意模块） | ✅ |
| 生成并自校验 `vendor_boot_novr.img`（89,243,648 B） | ✅ 已上传 release `z8-vendor-boot` |
| 写 `tools/repack_boot.py`（boot.img 重打包） | ✅ |
| CI 自动产出 `boot_z8.img`（16,396,288 B） | ✅ run `50325907915` |
| 上机 runbook | ✅ 本文档 |

**到此为止，所有不需要真机的准备都已就绪。** 下一步必须先上机验证第 2 节（只换 vendor_boot）——
那是风险最低、信息量最大的一步。
