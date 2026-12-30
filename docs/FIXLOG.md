# 7.3 内核 bring-up 变更台账（iQOO Z8 / MT6896）

> **本文件只做两件事**：① 记每轮改了什么、结论是什么（索引表）；② 记被推翻的结论。
> 方法与规程见 [`PROTOCOL.md`](PROTOCOL.md)；每轮详情见 [Issue #1](https://github.com/MengWanYu/mt6896-kernel-ci/issues/1)；
> 2026-12-27 阶段的历史快照见 [`archive/FIXLOG-historical.md`](archive/FIXLOG-historical.md)。

## 现行状态

**目标已达成**：7.3 内核能跑完初始化、挂上 super/system（9 个 erofs 逻辑分区）、
AVB 校验通过、`/dev/block` 就绪、vold 启动；`recovery: Starting recovery` 出现 0 次。

**新的边界**（不在内核侧）：`/data` 的 FBE 需要 Trustonic TEE 的 keymaster，
而 `mcDrvModule.ko` 是 5.10 模块、在 7.3 上因 `struct module` 布局不兼容无法加载。

详情与证据锚点：见下方 §1 第 24 行 → Issue 评论；机制见 [`PROTOCOL.md`](PROTOCOL.md)。

## 1. 变更台账（按时间顺序）

| # | 提交 | 时间(UTC) | 改动 | 证据来源 | 验证结果 | 结论 |
|---|---|---|---|---|---|---|
| 1 | `ebef9f13` | 04:40 | config: `ANDROID_BINDER_IPC/BINDERFS/DEVICES` =y | expdb pstore 第 29.20 s：`servicemanager: ... //dev/binder failed ... Terminating` | 后续 XAGR 日志显示 servicemanager 该错误消失（init 已能跑） | ✅ 成立 |
| 2 | `f078a5c3` | 11:05 | config: `MEDIATEK_WATCHDOG` m→y | 原配置 `=m`，模块在原厂 5.10 ramdisk 里、7.3 加载不了 | `fastboot boot` 后复位时刻 **仍为 41~43 s，一分未变** | ❌ **无效**（见 §2 推翻） |
| 3 | `c35a2741` | 11:13 | debug: `# CONFIG_RANDOMIZE_BASE is not set` | 假设 KASLR 重定位撞上 RAM 启动新增的 96 MiB 保留块 | 该构建被取消（低价值）；日志后来证明 KASLR 正常：`Kernel Offset: 0x1ddd400000` | ❌ **无效**，已由 #4 撤回 |
| 4 | `e8b45cd9` | 11:22 | config: `XAGA_MARKER_WRITER` =y；撤回 #3 | 树内 `drivers/misc/Kconfig` 自述：把 printk 镜像进 log_store 保留区 `0x7ffbf000` 的 XAGR 环，扛 AP 看门狗复位，由 LK `PL_LOG_STORE` 恢复进 expdb | **成功**：expdb 内 `0x7E10000` 出现 `XAGR` 头（`cursor=total=49536`），解出 **971 行**内核日志 | ✅ **关键突破** |
| 5 | `e48dcbcd` | 11:41 | config: `REGULATOR_MT6363/MT6368/MT6315/RT5133` m→y | 见 #4 日志：`ufshci: deferred probe pending: wait for supplier .../regulators/VUFS12`，随后 init 找不到任何分区 → 杀 init → panic | 待构建验证 | ⏳ 待验 |
| 6 | `52103120332`（构建） | 11:47 | — | #5 触发 | **编译失败**：`ld.lld: error: undefined symbol: devm_extdev_io_device_register`，`>>> referenced by rt5133-regulator.c:535` | ❌ 把 RT5133 一起内建是越界 |
| 7 | `f9a98de5` | 11:50 | config: 撤回 `REGULATOR_RT5133=y`，保留 MT6363/MT6368/MT6315 | #6：RT5133 依赖 extdev 供应商；UFS 只需 mt6363 的 `VUFS12` | 待验证 | ⏳ |
| 8 | `52104508781`（构建） | 12:00 | config: `DM_LINEAR/DM_ZERO`（上一轮） | 预判 super 需要 dm-linear | 实测：`CONFIG_DM_LINEAR` **不存在**（该树 dm-linear.o 无条件编进 dm-mod）；MT6368 仍是 `=m`（`depends on MFD_MTK_SPMI_PMIC=m`） | ⚠️ 无效项已识别 |
| 9 | （实测） | 12:03 | — | 用 #8 的镜像 `fastboot boot` | UFS **仍 deferred**；XAGR 显示 `spmi-mtk 1c804000.spmi: [PMIF]:failed to get clock: -2` | ❌ regulator 只是下游症状 |
| 10 | `a2ceaabd` | 12:06 | patch `0002-spmi-optional-vlp-clocks.patch`：`of_clk_get_by_name` 失败改为 warn+跳过并压缩数组；工作流改为遍历 `patches/0*.patch` | #9 的 `-2`：这棵树**没有 mt6895 的 `vlp_cksys` 时钟 provider**（只有 `clk-mt8196-vlpckgen.c`），而 vivo 5.10 DT 的 `spmi@1c804000` 把三个 `vlp_*_clk_mux` 指向 `syscon@1c013000`（`mediatek,mt6895-vlp_cksys`） | 构建中（`52105941803`）；判据=不再有 `failed to get clock: -2`、`VUFS12` 出现、`/dev/block` 出现 | ⏳ |
| 11 | `11dd8229` | 12:20 | config: `MFD_MTK_SPMI_PMIC=y` | `mt6363` 从未实例化（MFD 是 =m） | XAGR `#9`：`mt6363-auxadc/-efuse/-consys/-mt6895-regulator` 全部出现；UFS 等待对象从 `VUFS12` 变为 `112bc000.syscon` | ✅ 成立 |
| 12 | `75c4da10` | 12:32 | config: `COMMON_CLK_MT6895_PERI=y` | `syscon@112bc000` 的驱动就是 `clk-mt6895-peri.c`（`.compatible="mediatek,mt6895-ufs_pdn_cfg"`），=m 时节点无人绑定 | XAGR `#10`：`112bc000/112b8000 syscon init begin/end` 均成功；UFS 首次真正 probe，但 `failed with error -110`(ETIMEDOUT) | ✅ 成立（卡点前移） |
| 13 | `a7bb2b96` | 12:41 | config: `MTK_SCPSYS=y`（`MTK_SCPSYS_PM_DOMAINS=y`） | ufshci 有 `power-domains = <&scpsys 2>` | XAGR `#11`：SCPSYS 自身 defer —— `Subsys clk get fail -517` / `mm_infra: subsys clk unavailable`（`clk-mt6895-mminfra.c` 不在 Makefile 里，该 provider 本树不存在）；~~UFS 仍 `-110`~~ **【已更正】**：`#11` 全文 1042 行里 `-110` 出现 **0** 次、`ufshcd` 也是 **0** 次——`-110` 只存在于 `#10`（`ufshcd=3`）。启用 SCPSYS 后 UFS 从"probe 超时"退化为"根本不 probe" | ⚠️ 未解决（措辞已更正，见 §2） |
| 14 | `d2d13bcd` | 12:56 | config: `CMDLINE_EXTEND` + `loglevel=4` | 环容量 56 KB（`0xE000`）已被 1042 行撑满，UFS 早期细节被挤出 | 构建 `#12`：`total` 由 54311 **反升**到 54546、`ufshcd` 仍 0 | ⚠️ **无效**：`loglevel` 只压 console，`printk` 环仍全量记录 |
| 15 | `a9547f86` + `e90ec3c6` | 13:05 / 13:11 | patch `0002`：静音 early ioremap leak 的 WARN 寄存器转储（保留检测）；并用 `diff -u` 重生成（上一版字符串转义换行导致 `unterminated macro`） | leak 每轮占约 40 行环，把 UFS probe 细节挤出去 | 构建 `#13`：feat 位 `001→000`（leak 文本消失），`total` 54546→**44637**（回收 9,909 字符 ≈18%）；`ufshcd` 仍 0 | ✅ 补丁生效、环容量已回收；UFS 未动 |
| 16 | `d386245c` + `772fdced` | 13:22 / 13:35 | config: 关 `MTK_CLK_DISABLE_UNUSED`；patch: `clk_ignore_unused` 默认开 | **`#11` 原文第 873~895 行**：`disable_unused - ufspdn_u_0_hciaes` / `ufsao_u_ao_0_{sysclk,mmpsap,umpsap,rx_clk0,rx_clk1,tx_clk}` 等 11 个 UFS 时钟被 `clk_disable_unused` 关掉 | 构建 `#14`(nodisable) / `#15`(clk_ignore_unused)：`ufshcd` 均 0，且 `#11` 起连 `-110` 都不再出现 → 无从对照 | ⏳ 假设有直接证据但**未验证**（此时 UFS 连 probe 都进不去） |
| 17 | `643d3e63` → `e1581a7d` | 13:45 → 14:00 | patch `0004`(暂): scpsys 拿不到子域时钟时 warn+跳过、不再整体 defer → **已撤回** | `#11` 第 953/954 行：`Subsys clk get fail -517`、`mm_infra: subsys clk unavailable` | 构建 `#16`：feat 位变 `010`（skipped 文本出现），随即 **oops** —— `ERR_PTR(-517)`（`0xfffffffffffffdfb`）被当成功指针解引用 → `Kernel panic: Oops` | ❌ 已撤回（把 defer 变成 oops，破坏性更大） |
| 18 | `19d7375f` + `f2aee56b` | 14:01 / 14:08 | patch `0004`(新): 给 `clk-mt6895-mminfra.c` 补 Kconfig+Makefile 编入内核，并去掉本树不存在的 `.remove = mtk_clk_simple_remove` | `clk-mt6895-mminfra.c` 在树里却**从未被构建**（这也正是它按另一版 clk 核编写、引用不存在符号的原因），导致 `mtk-scpsys` 拿不到 `mm_infra` 子域时钟而整体 defer | 构建 `#18`：`XAGA-MMINFRA: probe ret=0` 出现（feat 位 `100`）；`Subsys clk get fail` 消失 | ✅ 成立；但 SCPSYS 自身仍 `drv=NONE`（未绑定驱动），UFS 未启动 |
| 19 | `eb3ba858` | 14:19 | ci: 增量缓存只认**精确 key**（tree+configs+patches 哈希），补丁一变即全量重编 | 构建 `#17` feat[**110**]：撤回 scpsys 补丁**之后**，`Subsys clk get fail -517 (skipped)` 文本**仍在**——源码 mtime 被压到 2020，`make` 判定无需重编，陈旧 `.o` 被沿用 | 构建 `#18` feat[**100**]：skipped 文本消失、mminfra 在位、ioremap 噪音消失 → 无陈旧对象 | ✅ 成立。**判据固化**：日志里是否出现"已撤回补丁独有字符串" |
| 20 | `d90901fb` | 14:29 | patch `0005`：`mt6363-regulator` 自身 `of_node` 为 NULL 时回退到父 PMIC 的 `regulators` 子节点、按 regulator 名逐个匹配并即时 `of_node_put` | `#18` 第 807/816 行：`mt6363-mt6895-regulator: Failed to locate of_node [id: -1]`、`mt6368-regulator: Failed to locate of_node [id: -1]`。机制：MFD cell 的 `.of_compatible="mediatek,mt6363-regulator-mt6895"` 对应节点在 vivo 5.10 DTB 里不存在（容器节点名为 `regulators` 且无 compatible）⇒ `mfd_add_devices()` 匹配不到 ⇒ `config.of_node` 全 NULL ⇒ 消费者无法解析 `<&VEMC>`/`<&VUFS12>` ⇒ `ufshci` 永久 defer | 构建 `52122977556`（commit `d90901fb`）进行中 | ⏳ 待验：判据=该报错消失 → `ufshcd` 出现 → `/dev/block` / init 分区出现 |
| 21 | （纯源码核对，无提交） | — | 无改动：判定 `0005` 的前提是否成立 | ① `drivers/mfd/mfd-core.c` 的 `Failed to locate of_node` 打印在 `if (IS_ENABLED(CONFIG_OF) && parent->of_node && cell->of_compatible)` 块内 ⇒ **该行一出现就证明 `parent->of_node` 非空**；② `drivers/regulator/of_regulator.c` 的 `regulator_of_get_init_node()` 取的是 **`config->dev`**（驱动里 `config.dev = pdev->dev.parent`），按 `desc->regulators_node="regulators"` 找容器、按子节点 `regulator-compatible` 比对 `desc->of_match`；③ `mt6363-mt6895.c` 的表项名是大写 `VUFS12`（`.name=#_name`、`.of_match=of_match_ptr(#_name)`），原厂 DT 里 `regulator-compatible="VUFS12"` | 三者对得上 ⇒ regulator 链本就通，`0005` 只是改了 `pdev->dev.of_node`，而核心根本不用它 | ❌ **`0005` 前提被推翻**，属空操作；保留不影响其他功能，但别再指望它出结果 |
| 22 | `d1762f03`（另含探针 `582cd344`） | 14:47 | config: `COMMON_CLK_MT6895_{CAM,MMSYS,IMG,MDPSYS,VCODEC}` 由 `=m` 改 `=y`；补丁 `0006` 在 `platform_probe` 三个静默返回点打印、`0007` 打印 scpsys/ufshci 的供应商链路 | 解析原厂 `vendor_boot` DTS：`power-controller@1c001000` 的 `clocks` 引用 17 个 provider，其中 `cam_main_r1a`/`camsys_*`(8)、`mmsys0/1`、`imgsys_main`、`mdpsys/mdpsys1`、`vdec_gcon_base`/`vdec_soc_gcon_base` 共 12 个落在上述 5 个 `=m` 符号上 ⇒ 模块不会加载 ⇒ provider 的 `of_node` 没有驱动 ⇒ **fw_devlink 判定供应商未就绪 ⇒ 该节点连 probe 都不进**（故日志里没有任何 `mtk-scpsys` 行、`drv=NONE`）⇒ genpd 不注册 ⇒ `ufshci` 的 `power-domains = <&scpsys 2>` 永远解析不到 ⇒ 无 `/dev/block` ⇒ init 轮询 10 s 后 panic。**反证**：该节点没有 `assigned-clocks`/`power-domains`，可排除 `platform_probe` 提前返回；`ufshci` 自己的 provider 全部内建（`_PERI=y`，日志里 `112bc000`/`112b8000` 两个 syscon init 均成功），所以它唯一未满足的依赖就是那个电源域 | 构建 `52125146210` 进行中（另有 `52124906719` 是"只有探针、没有修复"的对照组） | ⏳ 待验，三级判据：①`mtk-scpsys-mt6895 ... registered` 出现，或 `XAGA-LINK scpsys` 的供应商全部 `drv!=NONE`；②`ufshcd`/SCSI 扫描出现；③`/dev/block` 与 init 分区出现，不再 `Failed to mount required partitions early` |
| 23 | `0008` + `misc` 清零 | 05:0x | patch `0008`（ufshci LSDB quirk）；经授权 `fastboot erase misc` | ufshci 从 `drv=NONE` 变 `drv=ufshcd-mtk`、`scsi host0`；misc 原含 `boot-recovery` + `--wipe_data` | erofs dm-0/dm-1/dm-10..14 共 9 个逻辑分区挂载、EXT4 sdc15 r/w、AVB 校验、vold 启动，`recovery: Starting recovery` 0 次 | ✅ 达成（详见轮次 24 评论，锚点 `(17f41d8b…, 0x7E76000, 77930)`） |
| 24 | `264042e0` `6a84d7e0` `bd29cc69` `7a938ea3` `93761fea` `04b24634` `0fc750cf` | 05:0x | 记录规范化：台账回填 14~22、认副本改 build-id、Issue 表单+14 标签、FIXLOG 拆成 FIXLOG/PROTOCOL/archive、仓库瘦身（dts 压缩、10 个一次性 md 归档、建 reverse/tests） | 台账 470 行混装现行与历史；`#N` 会重复；`.github` 有 14 个 workflow 却零模板零标签 | `tests/run_tests.py` 全绿；14 个标签创建成功；仓库 1.64 MB → 0.82 MB | ✅ 成立（`04b24634` 是空 commit message 的反面例子，已在 `0fc750cf` 说明） |
| 25 | `28fe8822` `803468ab` `f23894e1` `a72ce063` | 05:2x~05:3x | 工具入库（5 py + 5 sh）、Release 改每 run 不可变 tag、`.gitignore` 挡逆向材料、树钉 sha、判据工具回归测试、ring 外遥测块（补丁 `0009`） | 脚本原在会话目录；Release 单 tag 会被覆盖；树按分支 clone 不可复现；`xagr_verdict` 曾在回绕时误报 | 钉树在 run 52230804267 实测通过（`钉住的 tree sha = a4ef3a18…`，rev-parse 一致）；`tests/run_tests.py` 15/15 全绿 | ✅ 成立（ccache 两次实测数字待补） |
| 26 | `2340edd` | 05:4x | `tools/boot_ramdisk.py` 支持 repack（lz4 legacy）；PROTOCOL §14 | 原厂 ramdisk 是 lz4 legacy；未压缩 cpio 会让设备挂死 103 秒；python-lz4 `store_size` 默认 True | lz4 往返逐字节一致（2,605,568 → 1,413,625 → 同）；生成镜像回读 17 条目 | ✅ 成立（early adbd 尚未上机验证） |
| 27 | `a72ce063` `2340eddd` `03e7c114` `f1a40575` `fc6a4b79` | 06:0x~06:5x | 补丁 `0009` 环外遥测块 + `tools/xagr_telemetry.py`；`tools/boot_ramdisk.py` 支持 repack（lz4 legacy）；`tools/ci_ccache_report.sh`；补丁 `0010` mtk_wdt 早期窗口武装 | 文本环 56 KB 必回绕（一次启动 157 KB）、"没有某行"无法区分没发生；改 ramdisk 原先要等 20 分钟 CI；ccache 收益需同条件对照；挂死不复位则零证据 | ccache 同条件对照：`52232542848` 冷 20 分 01 秒/1.57% vs `52242385527` 热 **1 分 57 秒/99.76%**；`tests/run_tests.py` 15/15；lz4 legacy 往返逐字节一致；钉树在 `52230804267` 实测通过 | ✅ 成立（遥测块/early adbd/看门狗三项**待上机验证**） |
| 28 | `cb62fa6`…`e46c7b3`（轮次 28~33 的补丁 `0011`~`0027` 硬件迭代，台账见 #1 与 #4） | — | 补丁 `0011`~`0027`：Trustonic UBSAN、TOPRGU 90s 观测窗 + LKFB 屏显、显示/MML/mtk-mutex/SMI 栈修复、Z8DIAG、dvfsrc/emi 内建（R11~R16 六轮真机） | R16 expdb XAGR 锚点 **(75b033892106a74d, 0x7FC3000, 432327)**（run 52571360876） | 7.3 内核 **90s 零 panic**、OriginOS 5 用户态启动（init/audioserver/cameraserver/wificond）；85s 回 fastboot = TOPRGU 窗口**按设计触发**（ring 末行 `XAGA-WDT: observation window (90 sec) expired -> TOPRGU warm reset`，全环无 Oops）；新边界 = surfaceflinger/audioserver/vendor.audio-hal/camera3rd-provider 崩溃循环（apexd revert）+ 原厂未开 USB 调试致无 ADB | ✅ 成立（R16 补账；后续 `6f94a55` 起 g_serial 串口通道待上机验证） |
| 29 | `fc51781` | 07:10 | patch `0033`：SELinux 策略未定义 `system:firmware_load` 时豁免固件加载检查；ACCDET 改用 MFD `ACCDET_IRQ` + AP EINT threaded oneshot；ASoC `Z8ASoC:` 诊断日志与 XAGA keys/late Z8DIAG | R23 锚点 **(7da8edb566d919f0, 0x7EA7000, 501097)**；R24 实测锚点 **(230adbaf4db02ce2, 0x7EE6000, 509262)**：ACCDET 风暴消除（`accdet pmic irq=279`）；ASoC 卡已实例化（`snd_ctl=1 snd_pcm=1`）；Mali `-13` 仍在且 `firmware_load` 豁免日志 0 次 | CI run 52700660993 成功；RAM 启动 90s 无 ADB，回原厂 | ⚠️ 部分成立（ACCDET/ASoC 诊断成立；Mali 根因已修正见 §2；[#5](https://github.com/MengWanYu/mt6896-kernel-ci/issues/5)） |
| 30 | `8d9be07` | 07:33 | patch `0034`：固件读取去掉 `scoped_with_kernel_creds()` 恢复调用者凭据（+`Z8FW:` 阶段日志）；Z8DIAG 用 `scoped_with_init_fs()` 并打印 `/proc/asound/cards`；AFE runtime PM 逐次日志降 `dev_dbg` | R24 锚点 **(230adbaf4db02ce2, 0x7EE6000, 509262)**：ACCDET 风暴消除、ASoC card0 已实例化（`snd_ctl=1 snd_pcm=1`）；Mali `mali_csffw.bin` 仍 `-13`，但 `firmware_load` 豁免日志 0 次，失败在 7.3 强制 kernel creds 的 `filp_open()` 阶段 | R25 锚点 **(c1f10847c9c7f74b, 0x7F25000, 477772)** 证实调用者凭据修复生效：`Z8FW: fs_read ... ret=0`、无 `-13`，新失败为固件头 0.1 不识别（转 R31）；`cards=[]` 推翻 R24 “card0 实例化”（见 §2） | ✅ 成立（[#6](https://github.com/MengWanYu/mt6896-kernel-ci/issues/6)，后续转 R31） |
| 31 | `fc0aaed` `a0e833e` `01ddd03` | 08:05 | patch `0035`：Mali 固件头 0.1 legacy interface 兼容（跳过 name/virtual_exe_start、virtual_exe_start=virtual_start）+ `Z8FW:` 阶段日志；AFE `aud_clks[]` 表错位修正与 probe 逐里程碑全局量；late `Z8DIAG` 增加 AFE/Mali/USB gadget 状态；`configs/z8_minimal.config` 内建 `CONFIG_COMMON_CLK_MT6895_ADSP=y`；`01ddd03` 修复 `shared_interface`（`void *`）强制转换编译错误 | R25 锚点 **(c1f10847c9c7f74b, 0x7F25000, 477772)**：调用者凭据修复生效（`Z8FW: fs_read ... mali_csffw.bin ... ret=0`，无 `-13`）；Mali 新失败 `Firmware header version 0.1 not understood`；ASoC `cards=[]` 且 machine `ret=-517`；原厂 DTB `/mt6895-afe-pcm@1e100000` 的 53 个 clocks 中前 20 个 phandle 0x7 指向 `/soc/syscon@1e100000`（`mediatek,mt6895-afe` → `clk-mt6895-adsp.c`，R22 out.config 为 `=m` 未内建）；AFE probe 日志位于 XAGK 满与环保留窗之间丢失，需全局 stage 取证 | R26 实测锚点 **(27285a298c8bd6ef, 0x7F64000, 771792)**（run `52710471114`）：AFE `stage=18 ret=0 clkst=5 miss=0/-1/none`，`afe component registered`；Mali `header 0.1 accepted legacy=1`、`entries parsed`、`mcu boot done`、`caps ok`，但在 `gpu_metrics` trace buffer 缺失处 `stage=7 ret=-2`；Bad page state ×25（`nonzero private`，Mali 失败清理路径 `example_mgm_free_page`）；ASoC 二次 probe 进入 `bind ... begin links=54`（XAGK 截断），late `card0=1 controlC0=1 pcmC0D0p=1 asound=0 cards=[]`；USB `g1=0 f1=0 UDC=[] state=[]`；无 Oops/panic | ✅ 成立（AFE + Mali 0.1 解析确认；新阻塞转 R32 [#7](https://github.com/MengWanYu/mt6896-kernel-ci/issues/7)） |
| 32 | `50ccc87` | 09:03 | patch `0036`：MT6895 Mali Makefile 关闭 `CONFIG_MALI_TRACE_POWER_GPU_WORK_PERIOD`（0.1 固件无 gpu_metrics trace buffer）；`kbase_clear_dma_addr_as_priv()` 清零 `page->private` 修 `nonzero private` Bad page；AFE gpio 缺失 state 日志降 `dev_dbg`；`soc-core.c`/`sound/core/init.c` 增加 bind/instantiated/`snd_card_register` stage 全局量与 `link init ok` 降噪；late `Z8DIAG` 增加 `snd_card_ref(0)` 状态与 `/` `/sys` `/proc` `/config` superblock 类型诊断 | R26 锚点 **(27285a298c8bd6ef, 0x7F64000, 771792)**：`Z8FW: load_init failed stage=7 ret=-2`（gpu_metrics 缺失）；`BUG: Bad page state ... nonzero private` ×25（`kbase_csf_firmware_unload_term` 清理路径）；late `card0=1 asound=0 cards=[]` | R27 实测锚点 **(cd1c71d3373a70e2, 0x7FA3000, 623132)**（run `52717346304`，`boot_z8.img` sha256 `f27a8ab18dcd1d4e54e4dd9d9837c981530beedaf559f1c943b8e6a0cdbd2ef3`）：`Bad page` 0 次、`gpu_metrics` 0 次；Mali 在 `Timeout (2739 ms) waiting for global request 10c0e` 后 `load_init failed stage=7 ret=-110` ×7（旧 1.1.0 固件不认 `GLB_REQ_CFG_EVICTION_TIMER` bit16）；late[1] `snd_ctl=1 snd_pcm=1 card0=1 asound=0 pd=1`、`asoc calls=3 bind=0 inst=1 sndreg=4/0/0 snd0=1 reg=1 link=1 id=mt6895mt6368`（声卡注册成功；`/proc/asound/cards` 为 SELinux search 限制）；USB `g1=0 f1=0 UDC=[] state=[]`；无 Oops/panic | ✅ 成立（[#8](https://github.com/MengWanYu/mt6896-kernel-ci/issues/8)，新阻塞转 R28） |
| 33 | `9bafa8c` | 09:29 | patch `0037`：Mali CSF 接口版本兼容——`global_iface.version` 1.1.0 旧固件跳过 post-1.1 的 timer CONFIG 寄存器（0x84/0x88）与 eviction timer 请求（bit16，需 >=1.3.0）、iterator trace（需 >=1.2.0 + feature 位）；`set_csg_suspend_timeout()` 旧接口直接返回，`global_init()` ACK IRQ mask 只留版本支持位并关闭旧接口 `fw_soi_allowed`；`global_init_on_boot()`/`global_reinit_complete()` 按版本生成 request mask；新增 `Z8FW: glb init ver=.. features=.. req_mask=..` 与超时 `Z8FW: glb timeout req_mask=.. glb_req=.. glb_ack=..` 日志，`caps ok` 加入 features | R27 锚点 **(cd1c71d3373a70e2, 0x7FA3000, 623132)**：`Bad page`/`gpu_metrics` 0 次；Mali 完成 0.1 解析/`mcu boot done`/`caps ok ver=0x1010000 groups=8` 后 `Timeout (2739 ms) waiting for global request 10c0e` ×7 → `load_init failed stage=7 ret=-110` ×7；旧 r38 接口 1.1.0 无 `GLB_REQ_CFG_EVICTION_TIMER`(bit16) 及 `GLB_IDLE_TIMER_CONFIG`/`GLB_PWROFF_TIMER_CONFIG`/`GLB_EVICTION_TIMER_CONFIG` 寄存器 | R28 实测锚点 **(ed7db550f580e9bd, 0x7FE2000, 474060)**（run `52721631781`，`boot_z8.img` sha256 `fad8453e6e90579db8042429b309ef64282fbcca815809d39fb38cb7d1407072`）：late[1..3] 均 `mali=8/0`（固件初始化完成）；`Timeout`/`load_init`/`Bad page`/`gpu_metrics`/`kbase`/`Oops`/`Kernel panic`/`BUG:` 均 0 次；`camera3rd` signal 11 与 `sys.init.updatable_crashing` 0 次；ASoC 仍 `bind=0 inst=1 sndreg=4/0/0`；USB `g1=0 f1=0 UDC=[] state=[]`、`adb=0`；用户态 `surfaceflinger`/`vendor.audio-hal`/`bootanim` 重启循环（VINTF 缺 `IVivoConfigStore`/`IComposer`/`audio.core.IModule`/`IAllocator`）、`vdc volume abort_fuse`、`/dev/stune/*/tasks` 缺失；90 s WDT 回 LK fastboot 后拉 expdb 并回原厂 | ✅ 成立（[#9](https://github.com/MengWanYu/mt6896-kernel-ci/issues/9)；新边界转 R29） |
| 34 | `11fc8d4` | 14:44 | patch `0038`：f2fs 新挂载接口接受并忽略原厂 fstab 的 `whint_mode=fs-based`（`Opt_whint_mode` + `fsparam_string` + no-op 分支） | R28 pstore sha256 `f4e6632d15e38021…`：`17.598676 f2fs: Unknown parameter 'whint_mode'` → `vold __mount(/data, f2fs) = -1 : Invalid argument` → `/data` 下全部 `Read-only file system`、tombstone 0。expdb 锚点 **(fd90b0068d1bcd2e, 无新副本, 474060)**（LK 未把 R29 的 log_store 落盘，最新副本仍是 R28） | R29 实测（run `52773087826`，`boot_z8.img` sha256 `129db087975dc51a56ee1b49f2cdc7b0b3011c611b6aa3e48521421c1433af70`；pstore sha256 `37ec5aa804c37b82…`，21.08–94.44 s）：`whint_mode`/`Read-only file system`/`Invalid argument` 0 次；`/dev/block/dm-52 /data f2fs rw,…,inlinecrypt`；adb t+21 s 上线（`7.3.0-z8+`、uid 2000、Enforcing）；`/data/tombstones` 新增 11 个 HWC tombstone（`setupHwcLayers+460` 空指针，tombstone `aa4867f51586c60f…`）；内核侧每次先打印 `[HRT] gles invalid, disp:3, head:0, tail:0` → `check_disp_info fail` → `layering_rule_start error:-14`（各 13 次）；`boot_progress_pms_system_scan_start` 17491 ms；94.4 s WDT 按设计复位，无 Oops/panic | ✅ 成立（[#10](https://github.com/MengWanYu/mt6896-kernel-ci/issues/10)；推翻“`/data` FBE 被 Trustonic 挡住”，新边界转 R30） |
| 35 | `d95328e` | 15:13 | patch `0039`：`check_disp_info()` 仅在 `layer_num > 0` 时校验 gles 范围（原厂 HWC 对无图层显示传 (0,0)） | R29 pstore sha256 `37ec5aa804c37b82…`：`gles invalid, disp:3, head:0, tail:0` → `check_disp_info fail` → `layering_rule_start error:-14`（各 13 次）；tombstone `aa4867f51586c60f…`：composer@2.3 SIGSEGV `setupHwcLayers+460` 空指针 | 已本地验证：`git -C work/src-tree apply -R --check patches/0039` 通过；CI 构建与 RAM 启动待验；判据 = pstore 中 `gles invalid`/`check_disp_info fail` 0 次、HWC tombstone 不再新增 R30 实测锚点 **(916c44733ef339a5, 无新副本, 474060)** + pstore `52ac0ff990f84c59…`（run `52780385017`）：`gles invalid`/`check_disp_info fail` **0 次**（原 13 次）；但 `layering_rule_start error:-14` 仍 14 次，失败点后移为 `_copy_layer_info_from_disp:3910 copy failed:(..,..), size:360` → `set_disp_info fail`；HWC tombstone `a4ee619f915081c7…` 仍为 `setupHwcLayers+460` 空指针 | ⚠️ 部分成立（[#11](https://github.com/MengWanYu/mt6896-kernel-ci/issues/11)）：gles 校验已放行；新失败 = 带标签用户指针被 `access_ok()` 拒绝，转 R31） |
| 36 | `9d4d92a` | 15:58 | patch `0040`：arm64 `access_ok()` 在 `!system_supports_mte()` 时对用户指针去标签（TBI0 本树无条件打开，原厂 HAL 的 binder 线程传 Android 堆带标签指针且未 prctl 选择加入） | R30 pstore `52ac0ff990f84c59…`：`_copy_layer_info_from_disp copy failed ... size:360` → `set_disp_info fail` → `layering_rule_start error:-14`（各 14 次）；tombstone `a4ee619f915081c7…`：composer x20/x23/x27/x28 = `b40000..`，`setupHwcLayers+460` 空指针 | 已本地验证：干净树 `git apply -v` 通过；CI 构建与 RAM 启动待验；判据 = `copy failed`/`set_disp_info fail` 0 次、HWC tombstone 不再新增 R31 实测锚点 **(fcf28a60c54356f7, 无新副本, 474060)** + pstore `d1f0a5564692b24c…`（run `52783777397`）：`copy failed ... size:360`、`set_disp_info fail`、`layering_rule_start error:-14` 仍各 **13 次**；HWC 新增 12 个 tombstone（08:00:18–08:01:17），仍为 `setupHwcLayers+460` 空指针；对照 R29 pstore `37ec5aa804c37b82…` 中 `dump_disp_info layer_info copy_from_user ret 0`：同一图层数组在无本补丁时即可读出 | ❌ **无效**（[#12](https://github.com/MengWanYu/mt6896-kernel-ci/issues/12)）：带标签指针不是该拷贝失败的原因，见 §2；转 R32 加原始指针诊断） |
| 37 | `aa4cd73` | 16:27 | patch `0042`：layering-rule 拷贝前打印 disp_idx/layer_num/源指针(`%px`)/gles 与 `input_config[0..3]`，失败时打印剩余字节数与 `access_ok()` 结果（仅诊断） | R31 pstore `d1f0a5564692b24c…`：失败行里的用户指针打印为 0，而同一 ioctl 前一步 `check_disp_info()` 已要求其非空 | 已本地验证：干净树 `git apply -v` 通过；CI 构建与 RAM 启动待验；判据 = `Z8LR:` 行给出真实的源指针、layer_num 与 access_ok 结果 R32 实测锚点 **(9a249f1760f1f8c5, 无新副本, 474060)** + pstore `0564e32deb8976b9…`（run `52790242353`）：`Z8LR: d0 ln=1 src=b4000070bf41fa30 … mml=0x0` 13 次；图层拷贝成功，失败的是紧随其后第 3917–3926 行的 `copy_from_user(mml_cfg[d], disp_info_user->mml_cfg[d], 360)`，HWC 传来的 `mml_cfg[0]` 为空 | ✅ **成立**（[#13](https://github.com/MengWanYu/mt6896-kernel-ci/issues/13)）：“copy failed”有两种出处，此前一直误判为图层拷贝；转 R33 核对结构体布局 |
| 38 | `e03b809` | 16:55 | patch `0043`：DRM 核心对 nr=0x45 的前两次调用打印 ioctl 命令号/`_IOC_SIZE`/驱动侧大小/kmalloc 大小，并转出用户结构体前 0x180 字节（仅诊断） | R32 pstore `0564e32deb8976b9…`：HWC 传来的 `mml_cfg[0]` 为空指针导致 `-EFAULT`；需判定是 HWC 本就传空，还是本树 `struct drm_mtk_layering_info` 与 vendor（Android 12 SP1A）编译所用布局不同 | 已本地验证：干净树 `git apply -v` 通过；CI 构建与 RAM 启动待验；判据 = `Z8LI:` 行中 in= 与本树 `sizeof(struct drm_mtk_layering_info)` 是否一致，`mml_cfg` 偏移处是否为 0 | ⏳ 待验（[#14](https://github.com/MengWanYu/mt6896-kernel-ci/issues/14)） |

---

## 2. 【已推翻】我在此阶段的错误结论（附推翻证据）

| 曾经的结论 | 推翻它的证据 | 教训 |
|---|---|---|
| “卡在 `device_initcall` 之前、`setup_arch` 极早期” | XAGR 日志显示内核跑完整个初始化并进入 userspace `init` | **没有日志就不要下“早期/后期”的判断**；“复位时间不变”不能推出“卡在某层之前” |
| “`vendor_boot` 128 MiB 分配把 LK 堆打爆，需要改 staging” | 修好后 `heap_grow` 消失，且 LK 侧 `[AVB] avb_ret = 0`；真因是**裸镜像缺 AVB footer**（见 HANDOFF §3） | 环形缓冲的旧记录会被当成新日志——按锚点定位，不以文件末尾为准 |
| “`POLICY.boot_ticket=1` 是放行 AVB” | HANDOFF §3：`boot_ticket` 只供 `smart_fbgate` 判断重启后是否跳过强制 fastboot，与 AVB 无关 | 机制名相近 ≠ 机制相同，要看代码 |
| “KASLR 重定位撞保留块” | 日志 `Kernel Offset: 0x1ddd400000`，KASLR 正常工作 | — |
| “40 秒是 TOPRGU 硬件看门狗” | XAGR 日志结尾 `Kernel panic - not syncing: Attempted to kill init` + `Rebooting in 15 seconds..` | 计时吻合 ≠ 因果成立 |
| “这次走了全量重编 / 缓存失效” | `52103120332` 分步耗时：恢复缓存 18 s（`out` = **2.2 G**）、编译 `Image.gz` **仅 23 s**（`52101001279` 为 48 s）；慢的是“释放磁盘 197 s + 取树 104 s”与排队 | 看**分步耗时**而非总时长；`cache-hit=false` 只代表精确 key 未命中，前缀 restore-keys 仍能恢复（`du -sh out` 才是证据） |
| “`spmi-mtk-pmif.c` 是生效的 SPMI 驱动，补它就能修 SPMI 时钟” | 打补丁后我加的 `clock %s unavailable` **出现 0 次**；真正的消息 `[PMIF]:failed to get clock: -2` 来自 `spmi-mtk-pmif-core.c`，且是 `dev_notice`（不致命），`spmi spmi-0:` 本来就注册成功 | 判据必须是“日志里出现我预期的行”；没有就是没生效 |
| “`CONFIG_DM_LINEAR` 缺失导致 super 挂不上” | `drivers/md/Makefile`：`dm-mod-y += … dm-linear.o`，dm-linear **无条件**编进 dm-mod；该树根本没有 `CONFIG_DM_LINEAR` 符号，我写的那行被 kconfig 静默丢弃 | 加配置前先在树里确认符号存在（`grep -n "config X" */Kconfig`），否则等于往空处写 |
| "#13 那一版 UFS 仍报 `-110` 超时" | `#11` 全文 1042 行里 `grep -c -- "-110"` = **0**、`ufshcd` = **0**；`-110` 只出现在 `#10`（`ufshcd=3`） | **换一个构建就必须把"上一份的观测"清零重测**；把旧结论顺延到新构建号上，会凭空造出一条因果 |
| "`loglevel=4` 能给 UFS 细节腾出环空间" | 构建 `#12` 的 `total` 由 54311 **升到** 54546 | `loglevel` 只影响 console 打印级别，`printk` 环形缓冲依旧全量记录——要减环内行数只能减少 `printk` 调用本身 |
| "撤回补丁后重新构建就等于补丁已消失" | `#17` feat[**110**] 里被撤回的 scpsys 补丁文本仍在；`#18` 换精确缓存 key 后才消失 | 增量构建 + 源码 mtime 被压到 2020 ⇒ `make` 不重编。**判据只能是"日志里有没有该补丁独有字符串"**，不是"我撤回了没有" |
| "内核打印的 `#N` 可以当构建身份" | `tools/xagr_copies.py` 实测同一份 dump 里 7 份副本的 `#N` 是 `#12`~`#18`，但 `#N` 只是 localversion 自增；同一 dump 里每份副本的 **build-id**（panic 行末尾 40 位十六进制）各不相同，只有它唯一 | 认副本必须用 **build-id**；`#N` 只能当弱提示，特征位只能判断"带了哪些补丁"，都不能判断"是不是这一版" |
| "Mali `mali_csffw.bin` -13 因原厂 5.10 策略缺少 `system:firmware_load`，跳过该检查即可加载"（轮次 29 / #5） | R24 实测锚点 **(230adbaf4db02ce2, 0x7EE6000, 509262)**：`-13` 仍出现约 45 次，而 `SELinux: firmware_load not defined` 日志 **0 次**；7.3 `_request_firmware()` 用 `scoped_with_kernel_creds()` 在读文件前切到 kernel SID，失败发生在 `kernel_read_file_from_path_initns()` 的 `filp_open()` 阶段，未进入 SELinux `kernel_read_file` 钩子 | 失败返回值要沿源码对到具体阶段；自己加的日志没出现 = 那条路径没执行到 |
| "ASoC card0 已实例化（`snd_ctl=1 snd_pcm=1`）"（轮次 29/30） | R25 实测锚点 **(c1f10847c9c7f74b, 0x7F25000, 477772)**：late `Z8DIAG` 三次均 `cards=[]`；machine 绑定仍 `ret=-517` | sysfs 节点存在 ≠ 声卡注册；判声卡必须读 `/proc/asound/cards` 内容 |
| "`/sys/class/sound/controlC0` 只是 class 占位、`cards=[]` 就证明声卡未注册"（轮次 30 §2 推理） | R26 实测锚点 **(27285a298c8bd6ef, 0x7F64000, 771792)**：late `card0=1 controlC0=1 pcmC0D0p=1`，而 `sound/core/init.c` 中这些节点只在 `snd_card_register()` 的 `device_add(&card->card_dev)`（:891）与 `snd_device_register_all()`（:906）后出现，`snd_card_new()` 仅 `device_initialize()`；`/proc/asound/cards=0` 疑为 `scoped_with_init_fs()` 看不到 `/proc`（R32 加 superblock 类型诊断）。R32 改为内核侧 `snd_card_ref(0)` / `bind instantiated` 全局量直接取证 | 路径探测前先确认当前 fs root/namespace 可见该 fs；sysfs 节点 + 源码路径可反推 `snd_card_register` 已进入，但不能只凭 `/proc` 路径缺失下"未注册"结论 |
| “判声卡必须读 `/proc/asound/cards` 内容；该路径为 0 或 `cards=[]` 就说明声卡未注册” | R27 实测锚点 **(cd1c71d3373a70e2, 0x7FA3000, 623132)**：late[1] `snd_ctl=1 snd_pcm=1 card0=1 asound=0 pd=1`、`asoc calls=3 bind=0 inst=1 sndreg=4/0/0 snd0=1 reg=1 link=1 id=mt6895mt6368`；`snd_card_register()` 走到 stage 4 无错，`snd_card_ref(0)` 有效、`card->registered=1`、`proc_root_link!=NULL`。`/proc/asound` 目录路径可见（`pd=1`）但 `/proc/asound/cards` 查询失败（`asound=0`），是 Android SELinux 限制 kernel/untracked_app 对 `proc_audio` 的 search（原厂 shell 也 Permission denied），不是声卡缺失 | 判注册状态优先读内核内存/全局量；路径可见性受 SELinux/命名空间影响，`cards=[]` 不能单独作为未注册证据 |
| “`/data` 的 FBE 需要 Trustonic TEE 的 keymaster，`mcDrvModule.ko` 是 5.10 模块在 7.3 上加载不了，所以 `/data` 挂不上”（现行状态 / §12 里程碑） | R28 pstore sha256 `f4e6632d15e38021…`：`vold: __mount(/dev/block/mapper/userdata → /data, f2fs) = -1 : Invalid argument`，紧挨着 `17.598676 f2fs: Unknown parameter 'whint_mode'`；R29 锚点 **(fd90b0068d1bcd2e, 无新副本, 474060)** + pstore `37ec5aa804c37b82…`：接受该参数后 `/data` 以 `dm-52` f2fs `rw,…,inlinecrypt` 挂载，tombstone 正常写入，`vivokeymaster TA version 200.100` 已加载。Trustonic `mdrv_open: call driver failed 514`（126 次）与 RPMB 报错仍在，但与挂载无关 | 刷屏的驱动报错不等于挂载失败原因；要读 vold/init 自己打出的那一行失败，再沿源码对到具体阶段 |
| “HWC 的 `copy_from_user` EFAULT 是因为 Android 带标签指针被 `access_ok()` 拒绝，放行即可修复”（轮次 36 / #12） | R31 实测锚点 **(fcf28a60c54356f7, 无新副本, 474060)** + pstore `d1f0a5564692b24c…`：`access_ok()` 放行带标签指针后 `copy failed ... size:360` 仍 13 次、HWC 仍崩；且 R29 pstore `37ec5aa804c37b82…` 在没有该放行时已出现 `dump_disp_info layer_info copy_from_user ret 0`，同一图层数组本可读出 | 寄存器里出现带标签指针 + 源码里有相关校验，不等于它就是失败原因；要看失败路径上是否真的卡在校验处，并先找同一路径上成功过的反例 |


---

## 12. 里程碑：init 挂上 super/system 并继续 Android 启动（2026-12-28 实测）

**判据（`tools/xagr_verdict.py` 输出，三级全过）**

```
① 电源域: XAGA-SCPSYS: registered 40 power domains
          XAGA-LINK scpsys: dev=1c001000.power-controller drv=mtk-scpsys-mt6895
② UFS:    XAGA-LINK ufshci: dev=112b0000.ufshci drv=ufshcd-mtk
          scsi host0
③ 分区:   /dev/block 出现，init: Running vmount verify partition
==> 三级全过
```

**关键日志（expdb/full_fnb3.bin，XAGR @0x7E76000，total=77930）**

```
erofs (device dm-0/dm-1/dm-10/dm-11/dm-12/dm-13/dm-14): mounted with root inode
EXT4-fs (sdc15): mounted filesystem bdb22af4-… r/w
init: Running vmount verify partitions start
init: [libfs_avb] AVB VERSION1
vold: Vold 3.0 (the awakening) firing up
recovery: Starting recovery  → 出现 0 次
```

即：`super` 的动态分区被 liblp 映射成 dm、9 个逻辑分区 erofs 挂载成功、userdata 以 EXT4 r/w 挂上、
AVB/dm-verity 校验跑通、vold 起来。**"init 找不到分区就 panic" 的阶段彻底结束。**

**怎么从 recovery 循环跳出来的**：`misc` 里原本躺着
`boot-recovery` + `recovery --wipe_data --reason=fs_mgr_mount_all|others|0_0_0`（备份 `expdb/misc_now.bin`，
sha256 `e9e3778a…`）。`force_normal_boot=1` 绕不过它（它只影响按 bootreason 判定的那条路）。
经用户授权 `fastboot erase misc` 后（回读前 4 KB 全零），下一次启动才走到正常路径。

**新的边界（不是内核问题）**：正常启动最后停在

```
vdc: Command: cryptfs mountFstab /dev/block/by-name/userdata /data false  Failed: Status(-8, EX_SERVICE_SPECIFIC)
reboot: Restarting system with command 'recovery'
```

`/data` 的 FBE 挂载失败，init 自己 `reboot recovery`。内核侧该有的全在：
`DM_DEFAULT_KEY` / `DM_CRYPT` / `FS_ENCRYPTION` / `FS_ENCRYPTION_INLINE_CRYPT` /
`BLK_INLINE_ENCRYPTION` / `SCSI_UFS_CRYPTO` / `CRYPTO_XTS` / `KEYS` 全部 `=y`。
缺的是 keymaster/keymint（Trustonic TEE HAL）——属于 vendor 模块，与 FIXLOG §10.3 的结论一致。

**取证规则的修正**：`fastboot boot` 之后**无论 panic 还是卡死，都不会写 pllog/XAGR**；
只有上电（preloader）才会。实测：连续两次 boot 后 dump 的时间戳上限与 recovery 次数完全不变。


---
