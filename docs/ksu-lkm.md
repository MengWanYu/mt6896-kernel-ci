# KernelSU 在 7.3 上的实际障碍（实测结论）

目标：用我们自己的 7.3 树（xaga `android18-7.3`）编一个 `kernelsu.ko`（LKM 模式），
让 Z8 在 7.3 内核上能 root。

流水线：`.github/workflows/ksu-lkm.yml`，run `50332918456`（failure）。

## 做了什么

1. 克隆 xaga 7.3 树 + `tiann/KernelSU`（main）
2. 把 `KernelSU/kernel` 软链到 `src/drivers/kernelsu`，并在 `drivers/Kconfig` / `drivers/Makefile` 挂上
3. `gki_defconfig` 基础上开 `CONFIG_KSU=m`、`KPROBES`、`EXT4_FS`、`MODULES`
4. `make modules`

**集成与配置全过**（第 4-6 步 success），挂在最后的 modpost。

## 失败原因：缺 10 个内核导出符号

```
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'path_umount' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'strncpy_from_user_nofault' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol '__arm64_sys_close' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'kallsyms_lookup_size_offset' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol '__tracepoint_sys_enter' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol '__tracepoint_sys_exit' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'init_mm' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol '__set_fixmap' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'copy_to_kernel_nofault' undefined!
ERROR: modpost: drivers/kernelsu/kernelsu.ko: symbol 'dcache_clean_inval_poc' undefined!
```

## 这说明什么

KernelSU 的 LKM 形态**要求内核侧导出这些符号**。这不是 7.3 特有的问题——KSU 一直是
"内核补丁 + 用户态"的组合，`setup.sh` 之类的集成脚本会往内核树里加 `EXPORT_SYMBOL`
（以及 `path_umount` 这类 KSU 专属函数）。

我们只做了"把 kernel/ 目录挂上去"，**没做那套导出补丁**，所以 modpost 阶段缺符号。

## 两条可行路线（都还没做）

| 路线 | 做法 | 代价 |
|---|---|---|
| **A. 补导出** | 按上面 10 个符号逐个加 `EXPORT_SYMBOL_GPL`，`path_umount` 需要自己实现（KSU 上游有参考实现） | 要改 7-8 个内核文件，逐个验证 |
| **B. 换上游** | 用 ReSukiSU / SukiSU-Nova 这类明确声明支持新内核的下游，它们自带导出补丁与兼容层 | 要先确认它们支持 7.x |

## 对整体计划的影响

**目前的内核产物（`Image.gz` / `boot_z8.img`）里没有任何 root 方案。** 上机后的状态会是：
内核能起来（如果一切顺利），但**没有 root**。

三个选择：

1. 先不 root，用 `adb` 做调试（需要 userdebug/eng 或者至少 `adb root` 可用——
   stock 是 `buildvariant=user`，可能不行）
2. 走路线 A，把 10 个导出补齐后再编一次（约 1 轮构建 + 调试）
3. 走路线 B，先看 ReSukiSU/SukiSU-Nova 的内核补丁是否覆盖 7.3

**建议顺序：B → A**。先看别人是否已经解决，能复用就不自己写。

## 复现

```bash
gh workflow run ksu-lkm.yml
gh run view <run-id> --log | grep "symbol .* undefined"
```
