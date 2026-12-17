# GPU 决策：Mali r38（实机）vs r54（xaga 7.3 树）

## 事实

| 侧 | 证据 | 版本 |
|---|---|---|
| iQOO Z8 实机 | `vendor_dlkm` 里的模块名：`mali_kbase_mt6895_r38.ko`、`mali_mgm_mt6895_r38.ko`、`mali_prot_alloc_mt6895_r38.ko` | **r38** |
| xaga 7.3 树 | `drivers/gpu/mediatek/mali-valhall/`（`base`、`gpu`、`Makefile`），提交记录写着 port Mali **r54p1** | **r54** |
| xaga 配套用户态 | 仓库 `xaga-android18-7-3-devs/android_device_xiaomi_libmali-r54`，描述 "libmali v1.r54p1 userspace from aristotle"，内含 `proprietary-files.txt`、`extract-files.py` | **r54** |

## 为什么这是个硬决策点

Mali 的 kbase 内核驱动与用户态 `libmali.so` 之间是**版本锁定的 ABI**：ioctl 号、结构体布局、内存管理命令集都随版本变化。跨版本组合的结果不是"性能差"，而是**直接初始化失败**（`kbase` 打不开 GPU 或 HAL 崩溃）。

## 两条路

### 路线 A：降级内核驱动到 r38（❌ 不可行）

需要 vivo 的 r38 kbase 源码。但已查明 vivo 公开的源码是纯 ACK 5.10.233，**不含任何 vivo/MTK 设备代码**（见 [vivo-vs-ack.md](vivo-vs-ack.md)）。r38 驱动只存在于实机内核镜像的二进制里，无法反向还原成可编译源码。

结论：**这条路走不通**，除非放弃源码级可维护性去做二进制替换（不可接受）。

### 路线 B：整体切到 r54（✅ 推荐）

内核侧用 xaga 树的 `mali-valhall`（r54），用户态用 `android_device_xiaomi_libmali-r54` 提供的 blobs。两边版本一致，ABI 匹配。

代价与注意点：

1. **必须换用户态**：这是 ROM 级改动（往 vendor 分区放新的 `libmali.so` 等），不是刷个 boot 镜像就能生效的。
2. **固件要配套**：Mali 固件（`mali_*.bin` / `gpu_fw`）与 kbase 版本相关，DT 里 `gpu` 节点的固件名要对上。实机 `gpueb` 分区在 r38 下生成，切 r54 后需要 xaga 侧对应的固件（`vendor_dlkm`/`vendor` 里取）。
3. **DVFS 交互**：xaga 的提交里有 `gpu: mali: stop the MT6895 DVFS policy fighting GPUEB`、`run MT6895 GPU DVFS from kbase`——说明 r54 在 MT6895 上的 DVFS 是踩过坑的，Z8 沿用时要一起带上这些补丁。

## 结论

**走路线 B：内核 r54 + 用户态 r54，成对替换。**

移植顺序上的含义：GPU 不是"先求能开机"阶段的事。Phase 1 应该让 mali **完全不起**（`CONFIG_MALI_*` 关掉、DT 的 gpu 节点留空），先把串口/存储/显示面板点亮；等系统能起来，再整对换成 r54。

## 待验证（做成 TODO）

- [ ] 从实机 `vendor` 分区确认当前 `libmali.so` 的确切版本号（`strings libmali.so | grep -i r38`），锁定基线
- [ ] 确认 Z8 的 `gpueb` 固件与 xaga 的是否同源（MT6895 同平台，可能通用）
- [ ] 在云端单独编一次 `mali_kbase` 模块，确认 r54 能在 7.3 + clang-18 下产出 `.ko`
