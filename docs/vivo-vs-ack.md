# vivo 公开内核源码 vs Google ACK 5.10.233 差异比对报告

**比对对象**

| 侧 | 位置 | 说明 |
|---|---|---|
| ACK 5.10.233 | `ack/ack233-meta`（blobless 克隆）+ `ack/ack233.tree` | tag `android12-5.10.233_r00`，HEAD `5c3dd95c7d4d`，提交时间 2025-01-13，`Makefile` 自述 `VERSION/PATCHLEVEL/SUBLEVEL = 5/10/233` |
| vivo 公开源码 | `vivo-mt6896` | iQOO Z8（MT6896/MT6895 平台）内核源码解包树，文件时间戳 2025-11-24 |

**比对方法**：逐文件计算 git blob sha1（`git hash-object --no-filters`），与 ACK `git ls-tree -r` 的 blob sha 对撞。结果文件 `ack/diff-233.json`。
本报告只对既有结果做统计与判读，未重新计算哈希。

---

## 1. 概览表

### 1.1 逐文件对撞结果

| 类别 | 数量 | 占比 | 备注 |
|---|---:|---:|---|
| **identical**（blob sha 完全相同） | **70 933** | **99.883 %** | 分母为 ACK 的 71 016 个常规文件 |
| **modified**（路径存在、内容不同） | **61** | **0.086 %** | 全部 61 个已逐个 diff，见第 3 节 |
| **only-in-vivo**（vivo 有、ACK 无该路径） | **4 214** | — | 其中 4 211 条是解包假象，仅 3 条为真实新增，见第 2 节 |
| **only-in-ACK**（ACK 有、vivo 无该路径） | **22** | 0.031 % | 13 条 Windows 大小写冲突、8 条 dotfile、1 条空文件，见 1.3 |

### 1.2 数量闭环（把 39 个符号链接算进来才能对上）

ACK 全树 71 055 条 = **71 016 常规文件**（70 419 × `100644` + 597 × `100755`）+ **39 个符号链接**（`120000`）。
`diff-233.json` 的比对脚本对 `120000` 条目做两侧跳过，因此：

```
71 016 常规文件 = 70 933 identical + 61 modified + 22 only-in-ACK           ✓ 恰为 71 016
39 个符号链接   = 21 个在 vivo 侧被展开成同名实体文件（内容为目标文件内容）
                + 13 个在 vivo 侧被展开成目录（共贡献 4 211 条 "only-in-vivo"）
                +  5 个在 vivo 侧彻底缺失                                  ✓ 恰为 39
vivo 全树 75 229 文件 = 70 994（对得上 ACK 常规文件）+ 21（对得上 ACK 符号链接路径）+ 4 214 ✓
```

**结论性事实：vivo 这棵树里没有任何一个符号链接**（ACK 的 39 个 symlink 无一保持原样）；同时 597 个 `100755` 可执行位在解包后仍然保留（抽查 `scripts/kconfig/merge_config.sh`、`scripts/dtc/dtx_diff`、`scripts/setlocalversion` 均为 `-rwxr-xr-x`），说明解包过程丢掉的是「链接语义」，不是「权限位」。

### 1.3 22 条 only-in-ACK 的性质：几乎全是解包副作用，不是 vivo 删代码

| 性质 | 条数 | 证据 |
|---|---:|---|
| **Windows 大小写冲突** | 13 | 这些路径在 ACK 里存在「仅大小写不同」的同名孪生文件，NTFS 只能留一个。例：`xt_DSCP.h`↔`xt_dscp.h`、`xt_MARK.h`↔`xt_mark.h`、`xt_RATEEST.h`↔`xt_rateest.h`、`xt_TCPMSS.h`↔`xt_tcpmss.h`、`xt_connmark.h`↔`xt_CONNMARK.h`、`ipt_ecn.h`↔`ipt_ECN.h`、`ipt_ttl.h`↔`ipt_TTL.h`、`ip6t_HL.h`↔`ip6t_hl.h`、`net/netfilter/xt_DSCP.c`↔`xt_dscp.c`、`xt_RATEEST.c`↔`xt_rateest.c`、`xt_tcpmss.c`↔`xt_TCPMSS.c`、`xt_HL.c`↔`xt_hl.c`，以及 `Z6.0+pooncelock+pooncelock+pombonce.litmus`↔`Z6.0+pooncelock+poonceLock+pombonce.litmus` |
| **dotfile 缺失** | 8 | 仓库根的 `.clang-format`/`.cocciconfig`/`.get_maintainer.ignore`/`.gitattributes`/`.gitignore`/`.mailmap`，加 `Documentation/devicetree/bindings/.yamllint`、`samples/fanotify/.gitignore`。注意 vivo 树里其余 **265 个** `.gitignore` 类 dotfile 都在，所以这不是「隐藏文件被整体过滤」，更像是发布打包脚本在根目录做过清理。对编译无影响 |
| **空文件** | 1 | `tools/testing/selftests/tc-testing/plugins/__init__.py`，blob = `e69de29b…`（空），被解包工具丢弃 |

> 已核实 13 条大小写冲突中每一个「存活下来的孪生文件」都在 vivo 树内，因此可以排除「vivo 删了 netfilter 实现」这种解读。

---

## 2. added 分析（4 214 条）

### 2.1 结论先行

| 分组 | 条数 | 占 added | 判定 |
|---|---:|---:|---|
| `scripts/dtc/include-prefixes/` 下 | **4 211** | **99.93 %** | **解包假象**，非 vivo 新增 |
| 其余真实新增 | **3** | 0.07 % | 见 2.4，属上游 dma-buf 功能前向移植 |

### 2.2 `scripts/dtc/include-prefixes/` 为什么是假象

在 ACK 5.10.233 里，`scripts/dtc/include-prefixes/` 下只有 **13 个符号链接**（`120000`），指向 13 个真实目录：

| ACK 中的符号链接 | 指向 |
|---|---|
| `scripts/dtc/include-prefixes/arc` | `../../../arch/arc/boot/dts` |
| `scripts/dtc/include-prefixes/arm` | `../../../arch/arm/boot/dts` |
| `scripts/dtc/include-prefixes/arm64` | `../../../arch/arm64/boot/dts` |
| `scripts/dtc/include-prefixes/c6x` | `../../../arch/c6x/boot/dts` |
| `scripts/dtc/include-prefixes/dt-bindings` | `../../../include/dt-bindings` |
| `scripts/dtc/include-prefixes/h8300` | `../../../arch/h8300/boot/dts` |
| `scripts/dtc/include-prefixes/microblaze` | `../../../arch/microblaze/boot/dts` |
| `scripts/dtc/include-prefixes/mips` | `../../../arch/mips/boot/dts` |
| `scripts/dtc/include-prefixes/nios2` | `../../../arch/nios2/boot/dts` |
| `scripts/dtc/include-prefixes/openrisc` | `../../../arch/openrisc/boot/dts` |
| `scripts/dtc/include-prefixes/powerpc` | `../../../arch/powerpc/boot/dts` |
| `scripts/dtc/include-prefixes/sh` | `../../../arch/sh/boot/dts` |
| `scripts/dtc/include-prefixes/xtensa` | `../../../arch/xtensa/boot/dts` |

vivo 的源码包在 Windows 侧解包时，工具把这 13 个目录型符号链接**按目标内容实体化成了真目录**，于是那 4 211 个原本「通过链接被引用一次」的 dts/dtsi/dt-bindings 文件，在这里变成了 `scripts/dtc/include-prefixes/...` 下的**第二份拷贝**，从而全部落进 "only-in-vivo"。

**证据（4211/4211 全部命中，不是抽样）**：把每条 `scripts/dtc/include-prefixes/<子目录>/<rest>` 映射到符号链接目标 `<target>/<rest>`，逐个字节比对 vivo 树内的两份拷贝 —— **4211 条全部存在、4211 条内容完全一致、0 条不一致**。

按子目录分布（与链接目标的规模一致）：

| 子目录 | 条数 | 子目录 | 条数 |
|---|---:|---|---:|
| `arm` | 2 188 | `arc` | 28 |
| `arm64` | 802 | `xtensa` | 12 |
| `dt-bindings` | 636 | `c6x` | 11 |
| `powerpc` | 402 | `h8300` | 4 |
| `mips` | 117 | `microblaze` / `nios2` / `openrisc` | 3 / 3 / 3 |
| | | `sh` | 2 |
| **合计** | | | **4 211** |

**占比**：4 211 / 4 214 = **99.93 %**；4 211 / 71 055（ACK 全树条目）= 5.93 %；4 211 / 75 229（vivo 全树文件）= 5.60 %。

### 2.3 这批假象的工程含义

1. 它们**不构成代码差异**：ACK 侧不存在这些路径的独立 blob，vivo 侧的两份拷贝内容一致，`git status` 在 Linux 上不可能产生这些条目。
2. 它们会让「胜者比例」严重失真：若按「vivo 75229 文件中有 4214 个文件 ACK 没有」来读，会误判为 5.6 % 的新增代码；实际新增代码只有 3 个文件、共 13.2 KB。
3. 这批 dts 是给 dtc 用的 `include` 搜索路径，全都不是 MT6896 平台产物（arm/arm64/powerpc/mips 各家板级 dts 都在），与设备无关。

### 2.4 3 条真实新增（逐条列出）

| 路径 | 大小 | 判定 |
|---|---:|---|
| `drivers/dma-buf/dma-fence-unwrap.c` | 4 718 B | 上游 dma-buf 新文件 |
| `drivers/dma-buf/st-dma-fence-unwrap.c` | 6 204 B | 上游 dma-buf selftest |
| `include/linux/dma-fence-unwrap.h` | 2 298 B | 上游头文件 |

这三条不是孤立文件，而是**一次完整功能前向移植**：文件头写着 `Copyright (C) 2022 Advanced Micro Devices, Inc. / Authors: Christian König`，即上游 dma_fence_unwrap 系列（v5.16 引入）；且第 3 节里 `drivers/dma-buf/Makefile`（新增 `dma-fence-unwrap.o`、`st-dma-fence-unwrap.o`）、`drivers/dma-buf/selftests.h`（新增 `selftest(dma_fence_unwrap, …)`）、`include/linux/dma-fence-array.h`（新增 `dma_fence_array_first/next` 与 `dma_fence_array_for_each`）、`drivers/dma-buf/sync_file.c`（改为用 unwrap 迭代器合并 fence）正好是这批文件的配套改动 —— 一个自洽的 backport，不是散落文件。

**因此：ACK 5.10.233 相对 vivo 源码，唯一真实的「新增代码」就是这一个 dma_fence_unwrap 前向移植（3 文件 + 17 个配套修改文件）。**

---

## 3. modified 分类（61 个）

### 3.1 总量与分类结果

61 个文件合计 **+2 080 / −1 732 行**（`diff -u` 全量统计）。按性质归为 4 类（把题目要求的「安全/稳定回合并」再拆成 1a/1b，因为数据里这两类性质明显不同，混在一起会高估安全补丁占比）：

| 类别 | 文件数 | 占比 | 说明 |
|---|---:|---:|---|
| **①-a 上游 bugfix / 安全修复** | **21** | 34.4 % | 单点修复，形态为「几行判断/顺序/加锁调整」 |
| **①-b 上游功能前向移植（非安全）** | **25** | 41.0 % | dma-buf unwrap 系列 + f2fs/unicode 新特性 + krealloc_array |
| **② Android / GKI 调整** | **15** | 24.6 % | ABI 清单、build.config、android_kabi.h、vendor_hooks + hook 调用点 |
| **③ 无法对应 upstream 的 vivo 自研改动** | **0** | 0 % | 无任何带 vivo/MTK 命名的私有逻辑 |
| 合计 | **61** | 100 % | |

**全局反证**：vivo 树内**不存在** `vendor/`、`drivers/misc/mediatek/`、`drivers/vivo/`、`kernel/mtk/` 等任何平台/厂商代码目录；61 个 diff 里也搜不到 `vivo`/`mediatek`/`mtk`/`mt6896` 之类标识（`xiaomi` 唯一一次出现是 ACK 自带的 f2fs 文档 `Contact:` 行，属上游原文）。

### 3.2 ①-a 上游 bugfix / 安全修复（21 个）

| 文件 | 改了什么（代表性问题） | 体量 |
|---|---|---:|
| `kernel/time/posix-cpu-timers.c` | `handle_posix_cpu_timers()` 入口加 `if (tsk->exit_state) return;`，防 `release_task()` 并发导致 `timer->it.cpu.firing` 漏判（UAF 型竞争） | +9 |
| `arch/arm64/kvm/guest.c` | `switch (*vcpu_cpsr(vcpu))` → `switch (*vcpu_cpsr(vcpu) & PSR_AA32_MODE_MASK)`，修正 32 位 guest 寄存器窄化判定 | ±1 |
| `drivers/usb/dwc3/core.c` | 删掉 `dwc3_suspend_common/resume_common` 里包 `dwc3_gadget_suspend/resume` 的 `spin_lock_irqsave`（持锁进 gadget 回调的死锁/睡眠问题） | −6 |
| `drivers/usb/host/xhci-ring.c` + `xhci.h` | 新增 `TD_CLEARING_CACHE_DEFERRED` 状态，处理多 stream 下取消 TD 时「延迟移动 dq」，并在失败路径覆盖 deferred TD | +43/−11、+1 |
| `net/vmw_vsock/af_vsock.c` | 加 `proto.close = vsock_close`；`vsock_remove_sock()` 仅在 `SOCK_DEAD` 时解绑，避免 transport 重新指派时误删绑定 | +53/−30 |
| `fs/f2fs/file.c` | `if (to_reserved == 1)` → `if (reserved && to_reserved == 1)`，修压缩簇预留块回退 | ±1 |
| `drivers/hwtracing/coresight/coresight-etm4x-core.c` | 用 `drvdata->csdev->access` 替代临时 `csdev_access`（并 `WARN_ON(!csdev)`）；probe 失败时 `pm_runtime_disable` | +7/−2 |
| `block/bfq-cgroup.c` | 统一 `goto error` 出口修 `bfqg_stats_init` 失败时的统计资源泄漏 | +7/−5 |
| `drivers/powercap/dtpm_cpu.c` | `if (ret)` → `if (ret < 0)`（`freq_qos_add_request` 成功可返回正值） | ±1 |
| `sound/soc/codecs/hdmi-codec.c` | jack 上报改为「状态变了就记，`jack` 非空才上报」；`set_jack` 时补报初始状态 | +10/−2 |
| `drivers/usb/gadget/function/u_audio.c` | `snd_kcontrol*` → `snd_ctl_elem_id`（避免 kcontrol 释放后 `snd_ctl_notify` 用野指针）；`config_ep_by_speed`/`usb_ep_enable` 返回值检查 | +43/−18 |
| `drivers/usb/gadget/function/uvc_video.c` | `req_int_count++` 加 `buf->state != UVC_BUF_STATE_DONE` 前置条件 | ±2 |
| `fs/exfat/fatent.c` | `int i` → `sector_t i`，超大卷扇区计数溢出 | ±1 |
| `kernel/sched/fair.c` | `update_nohz_stats()` 移入 `nohz_balancer_kick()` 附近，去掉 `CONFIG_NO_HZ_COMMON` 未选时的无用分支 | +18/−22 |
| `arch/Kconfig` | `SHADOW_CALL_STACK` 增加 `depends on MMU` | +1 |
| `mm/damon/vaddr.c` | `#include <asm-generic/mman-common.h>` → `<linux/mman.h>` | ±1 |
| `mm/vmscan.c` | 删除多余空行（纯 whitespace） | −1 |
| `lib/test_ubsan.c` | `skip_ubsan_array[]` 加 `__used`，修 `W=1`/`-O2` 下 unused 告警 | +1 |
| `drivers/gpu/drm/radeon/.gitignore` | SPDX `MIT` → `GPL-2.0-only`（纯许可声明） | ±1 |
| `Documentation/usb/gadget-testing.rst` | NCM 参数表对齐全角（随上游文档整理） | +11/−11 |
| `Documentation/` 其余 1 个见 3.3 | — | — |

特征：这些改动的**每一处都是「最小修复补丁」形态**（判断加严、顺序调整、错误路径补齐、返回类型收紧），没有一处引入新结构体、新 sysfs 节点或新驱动框架 —— 与 LTS/ACK 的 backmerge 补丁形态一致。

### 3.3 ①-b 上游功能前向移植（25 个）

分三条独立的移植线：

**(1) dma-buf `dma_fence_unwrap` + 私有 stub fence（17 文件）**

| 文件 | 关键改动 | 体量 |
|---|---|---:|
| `include/linux/dma-fence-chain.h` | 新增 `dma_fence_chain_contained()`、`dma_fence_chain_alloc()/free()` | +42 |
| `include/linux/dma-fence-array.h` | 新增 `dma_fence_array_first/next`、`dma_fence_array_for_each()` | +19 |
| `drivers/dma-buf/dma-fence-array.c` | 落地上述两个函数 + `WARN_ON(!num_fences \|\| !fences)` | +32 |
| `drivers/dma-buf/sync_file.c` | 删除自带的 `sync_file_set_fence/get_fences/add_fence`（约 130 行），改用 unwrap 迭代器合并 fence | +20/−130 |
| `drivers/dma-buf/dma-fence.c` | 新增 `dma_fence_allocate_private_stub(ktime_t)`；stub fence 补 `DMA_FENCE_FLAG_ENABLE_SIGNAL_BIT` | +40/−12 |
| `drivers/gpu/drm/drm_syncobj.c` | `drm_syncobj_assign_null_handle()` 改返回 `int`，用 `dma_fence_allocate_private_stub(ktime_get())`（时间戳语义修复），并处理失败 | +22/−9 |
| `amdgpu_cs.c` / `i915_gem_execbuffer.c` / `msm_gem_submit.c` | `kmalloc(sizeof(*chain))`/`kfree()` → `dma_fence_chain_alloc()/free()` | 各 ±2~4 |
| `drivers/dma-buf/{Makefile,selftests.h,st-dma-fence-chain.c}`、`dma-fence-chain.c`、`include/linux/dma-fence.h`、`Documentation/driver-api/dma-buf.rst` | 编译入口、selftest 注册、`unrcu_pointer(cmpxchg(...))` 写法、文档章节 | 合计 +60 左右 |

这条线与第 2 节的 3 个新文件是**同一件事**，也是本次比对中最大的一块「非安全」差异。

**(2) f2fs / unicode 新特性（7 文件）**

| 文件 | 改动 |
|---|---|
| `fs/f2fs/f2fs.h` | 新增 `F2FS_MOUNT_RESERVE_NODE`、`root_reserved_nodes`、`__allow_reserved_root()` 重构 |
| `fs/f2fs/super.c` | 新增 `reserve_node=%u` 挂载参数与 `limit_reserve_root()` 双限额（块 12.5 % / 节点 12.5 %） |
| `fs/f2fs/dir.c`、`fs/f2fs/inline.c` | 查找路径加 `use_hash` 参数：`bucket_no = use_hash ? hash % nbucket : 0`，即新增 `linear_lookup` 线性查找模式 |
| `fs/f2fs/sysfs.c` | 新增只读 `encoding_flags`、feature 节点 `linear_lookup` |
| `include/linux/fs.h` | 新增 `SB_ENC_NO_COMPAT_FALLBACK_FL` 与 `sb_no_casefold_compat_fallback()` |
| `Documentation/{ABI/testing/sysfs-fs-f2fs,filesystems/f2fs.rst}` | 同步文档；`Date: April 2025`、`Contact: "Chao Yu" <chao@kernel.org>` |

**时间线索很关键**：文档里写 `Date: April 2025`，而 ACK 5.10.233 的提交时间是 2025-01-13 —— 这批代码来自**比 ACK 5.10.233 更晚的 mainline f2fs 提交**（2025 年），不是 5.10.y 稳定版内容。

**(3) `include/linux/slab.h` + 配套文档**：新增 `krealloc_array()`（`check_mul_overflow` + `krealloc`），`Documentation/core-api/memory-allocation.rst` 同步补一句说明。这也是 5.11 才有的 API，晚于 5.10 基线。

### 3.4 ② Android / GKI 调整（15 个）

| 文件 | 改动 | 体量 |
|---|---|---:|
| `android/abi_gki_aarch64.xml` | **ABI 定义文件被重新生成**：`elf-symbol` 从 7 226 → 7 247，**+21 / −0，crc 变更 0**；其余 ~1 700 行变动全在 `parameter`/`function-decl`/`var-decl` 等类型图上（librerepresentation 重算的结果） | +1 419/−1 392 |
| `android/abi_gki_aarch64_arg` | 追加 `__bitmap_weight`、`devm_backlight_device_register`、`devm_power_supply_get_by_phandle`、`iio_enum_*`、`pm_suspend_global_flags`、`power_supply_am_i_supplied` 等，删 `devm_regulator_get_exclusive` | +14/−1 |
| `android/abi_gki_aarch64_honor` | 追加 `profile_event_register/unregister`、`task_cputime_adjusted`、`netdev_get_name`、`tcp_send_active_reset`、`sock_i_ino`、`sock_from_file`、`tty_set_termios` 及 5 组新 tracepoint/traceiter | +18 |
| `android/abi_gki_aarch64_galaxy` | 追加 `scsi_device_resume` | +1 |
| `include/linux/android_kabi.h` | 新增 `ANDROID_KABI_BACKPORT_OK()` / `ANDROID_KABI_BACKPORT_USE()` 宏（ACK 后续才引入的「保留位可用于非 LTS backport」机制） | +19 |
| `build.config.gki.aarch64` | `Image.lz4` → `Image.gz`（`MAKE_GOALS` 与 `FILES` 两处） | ±2 |
| `build.config.gki-debug.aarch64` | 加 `TARGET_BUILD_VARIANT` 分支（`eng`/`userdebug` 追加 `eng.config`/`userdebug.config`），`POST_DEFCONFIG_CMDS=` | +9 |
| `include/trace/hooks/mm.h` | 新增 4 个 hook：`android_vh_should_fault_around`、`android_vh_do_read_fault`、`android_vh_filemap_read`、`android_vh_filemap_map_pages` | +13 |
| `include/trace/hooks/traps.h` | 新增 `android_rvh_handle_bad_stack` | +3 |
| `drivers/android/vendor_hooks.c` | 导出上述 5 个 tracepoint | +5 |
| `mm/memory.c` | `do_read_fault()` 埋 `should_fault_around` / `do_read_fault` 钩子 | +4/−1 |
| `mm/filemap.c` | `filemap_read` 与 `filemap_map_pages` 埋钩子（新增 `first_pgoff` 记录） | +4 |
| `arch/arm64/kernel/traps.c` | 内核栈溢出 `nmi_panic()` 前埋 `android_rvh_handle_bad_stack(regs, esr, far)` | +1 |
| `net/core/dev.c` | `EXPORT_SYMBOL_GPL(netdev_get_name)` | +1 |
| `net/ipv4/tcp_output.c` | `EXPORT_SYMBOL_GPL(tcp_send_active_reset)` | +1 |

三处逻辑闭环，说明这 15 个文件是**一次 GKI 接口扩展**：

- 新导出的 `netdev_get_name` / `tcp_send_active_reset`（`net/*` 两个 `EXPORT_SYMBOL_GPL`）→ 出现在 `abi_gki_aarch64_honor` 与 `abi_gki_aarch64.xml` 的新增符号里；
- 新增 hook 声明（`include/trace/hooks/*`）+ 导出（`vendor_hooks.c`）+ 调用点（`mm/memory.c`、`mm/filemap.c`、`arch/arm64/kernel/traps.c`）→ 对应 XML 里新增的 5 组 `__traceiter_*` / `__tracepoint_*`（共 10 个符号）；
- `iio_enum_read/write/available_read`、`iio_pollfunc_store_time`、`scsi_device_resume`、`sock_i_ino`、`sock_from_file`、`tty_set_termios`、`profile_event_register/unregister`、`task_cputime_adjusted` 等 11 个符号的加入，是给 vendor 模块（外挂 ko）用的 ABI 白名单。

### 3.5 ③ 无法对应 upstream 的 vivo 自研改动：0 个

61 个文件里没有发现以下任何一项，因此判定为 0：

- 无 vivo/MTK 命名的新符号、新 sysfs 节点、新 ioctl、新平台驱动；
- 无 `drivers/misc/mediatek`、`vendor/`、`arch/arm64/boot/dts/mediatek/mt6896*` 之类板级/平台代码（连目录都不存在）；
- 无厂商签名/魔数、无 `#ifdef CONFIG_VIVO_*` 之类私有配置门。

需要区分的是「**动机**是 vivo、**形态**是 GKI 管道」的少数条目：4 个 ABI 清单 + 2 处 `EXPORT_SYMBOL_GPL` + 5 个 vendor hook，本质是「为自己的 vendor 模块扩 ABI」，按形态归入 ②，但它们确实是这 61 个文件里最贴近「vivo 自己的需求」的部分。

---

## 4. 结论：vivo 公开的既不是「原封不动的 ACK 5.10.233」，也不是「带自研代码的设备内核」

### 4.1 判定

**「ACK 5.10.233 + 一批上游前向移植 + 少量 GKI ABI 扩展」，且不含任何设备/平台代码。**

- 不是「原封不动」：有 61 个文件内容不同、3 个文件是新增的，合计约 +2 080/−1 732 行改动 —— 用 sha 比对可以给出**硬证据**，vivo 未做「只删不添」的净化。
- 也不是「带自研的设备内核」：**0** 个文件含 vivo/MTK 私有逻辑，`vendor/`、`drivers/misc/mediatek/` 等目录完全不存在。这份包是 **GKI 部分的内核源码**，MT6896 的板级/外设驱动没有随它公开（结合 `device-facts.md`：实机 `vendor_boot`/`vendor_dlkm` 承载 DTB overlay 与 vendor 模块，与该结构一致）。

### 4.2 支撑数据（四条）

1. **重合度**：ACK 5.10.233 的 71 016 个常规文件中，**70 933 个（99.883 %）blob sha 完全相同**，61 个（0.086 %）不同，22 个缺失且几乎全是解包副作用。也就是说 ACK 文件里 **99.97 %** 的文件在 vivo 树中逐字节一致。
2. **新增几乎为零**：4 214 条 "only-in-vivo" 里 **4 211 条（99.93 %）** 是 `scripts/dtc/include-prefixes/` 的符号链接解包假象，且 4 211/4 211 逐字节等于其链接目标；真实新增只有 3 个 dma-buf 文件（13.2 KB）。
3. **改动方向单一**：61 个 modified 里 46 个（75.4 %）是上游 bugfix 或上游功能前向移植，15 个（24.6 %）是 GKI ABI/build 配置，**0 个**是自研逻辑。改动形态也一致 —— 最小修复补丁 + 2 次 backport 系列（dma_fence_unwrap、f2fs/unicode）+ 1 次 ABI 增补。
4. **时间戳可定位**：f2fs 文档写 `Date: April 2025`，晚于 ACK 5.10.233（2025-01-13）；`krealloc_array` 是 5.11 API；`dma_fence_unwrap` 是 v5.16 引入（文件头 `Copyright (C) 2022 AMD / Christian König`）。**这些都不是 5.10.y 稳定版会带的东西** —— 只能是 vivo（或其上游 BSP）自行从新内核前向移植。

### 4.3 由此可推的三条实务判断

1. **对移植/比对工作**：把 `scripts/dtc/include-prefixes/` 的 4 211 条当成「vivo 新增」会白干 —— 它们只是 dtc 的 include 搜索目录被展开；按本文剔除后，需要人工审视的差异只剩 **61 + 3 = 64 个文件**。
2. **对可复现构建**：这份源码可以直接当 android12-5.10 系 GKI 树使用（ABI 清单自带、`build.config.gki.aarch64` 改成了 `Image.gz`、`abi_gki_aarch64.xml` 已被重新生成，符号集 +21）；但 f2fs 行为已偏离 5.10 基线（`reserve_node`、`linear_lookup`、casefold 兼容回退标志），**用它对 5.10.233 的 f2fs 做镜像级对标需要单独核对**。
3. **对「公开源码合规」的解读**：vivo 履行的是 GPL 侧的「内核源码提供」，提供的是 GKI 共通部分；设备树、MTK 平台驱动、vivo 私有驱动不在这份包里（很可能以 vendor 模块 + dtbo 形式分发）。若目标是「完整复刻设备内核」，这份包**不够**，还需要 `vendor_boot`/`vendor_dlkm`/`dtbo` 三处（见 `device-facts.md`）。

### 4.4 残留不确定性（如实标注）

- **未用 upstream commit 号握实**：①-a/①-b 的归属依据是「代码形态 + 文件头 + 文档日期 + 不在 5.10.233 内」，本环境只有 ACK 的 blobless 仓，无法与 mainline tag 做逐 commit 对撞。个别条目（如 `linear_lookup`、`SB_ENC_NO_COMPAT_FALLBACK_FL`、`android_vh_filemap_*` 这组 hook）指向的具体上游版本号未核实，只确认「不属于 ACK 5.10.233」。
- **5 个符号链接在 vivo 侧彻底缺失**（`Documentation/Changes`、`sun8i-a23-ippo-q8h-v1.2.dts`、`sun8i-a23-ippo-q8h-v5.dts`、`sun8i-a33-et-q8-v1.6.dts`、`scripts/dummy-tools/nm`）。已确认这 5 个路径的**目标文件在 vivo 树中均存在**，因此倾向判定为打包/解包丢失而非删除，但无法 100 % 排除。
- **权限位只抽查**：597 个 `100755` 文件抽了 3 个，均在；未做全量 exec 位核对。

---

## 附录：数据来源与复现命令（非正文）

```bash
# 1) ACK 版本自证
git -C ack/ack233-meta log -1 --format='%H %ci %s'        # 5c3dd95c… 2025-01-13 android12-5.10.233_r00
git -C ack/ack233-meta tag --points-at HEAD                # android12-5.10.233_r00

# 2) ACK 树构成（71055 = 70419 100644 + 597 100755 + 39 120000）
awk '{print $1}' ack/ack233.tree | sort | uniq -c

# 3) include-prefixes 假象：13 个符号链接的目标
grep 'scripts/dtc/include-prefixes/' ack/ack233.tree | while read m t sha p; do
  echo "$p -> $(git -C ack/ack233-meta cat-file blob $sha)"; done

# 4) 4211 条实体化拷贝逐字节等于链接目标（脚本内已跑：4211/4211 identical）

# 5) 61 个 modified 的 ACK blob 与 vivo 版本 diff
#    python fetch2.py  → ackblobs/*，再 diff -u ackblobs/<path> vivo-mt6896/<path>

# 6) ABI XML 符号集比对（+21 / −0 / crc 0）
#    diff -u ackblobs/android__abi_gki_aarch64.xml vivo-mt6896/android/abi_gki_aarch64.xml
```

关键中间产物（均在 `ack/` 下，可复核）：`diff-233.json`、`ack233.tree`、`vivo-paths.txt`、`compare.py`、`ackblobs/`（61 个 ACK 侧 blob）、`all-diffs.txt`（61 个 diff 的 `head -60` 合集）、`fetch2.log`。
