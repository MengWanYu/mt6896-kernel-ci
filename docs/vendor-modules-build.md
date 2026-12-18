# 云端自产 vendor 模块：539 个，492 MB

流水线 `.github/workflows/vendor-modules.yml`，run **`50313110594`（success）**。

## 结果

| 项 | 值 |
|---|---|
| 模块数 | **539** |
| 总大小 | **492 MB** |
| 配置来源 | `gki_defconfig` + `vendor/xiaomi_mt6895.config` + `vendor/xaga.config` |
| 工具链 | clang-18 / lld-18（Ubuntu 24.04 自带） |

最大的几个：

| 模块 | 大小 |
|---|---:|
| `wlan_drv_gen4m_6895.ko` | 58 MB |
| `mali_kbase_mt6895.ko` | 32 MB |
| `mediatek-drm.ko` | 23 MB |
| `apusys.ko` | 17 MB |
| `mac80211.ko` | 17 MB |
| `mtk-cam-isp.ko` | 8.9 MB |

## 结论

**我们可以自己从源码产出整套 vendor 模块**，不依赖小米的打包产物，也不需要 Android 的 `repo`/`build.sh` 脚手架——标准 GitHub runner + clang-18 就够。

这直接支撑了"自制 ROM"的可行性：`vendor_dlkm` / `vendor_boot` 里的模块可以用我们自己的构建替换。

## 踩过的六个坑（都固化进流水线了）

| # | 现象 | 原因 | 处理 |
|---|---|---|---|
| 1 | 步骤显示成功但产出 0 个 `.ko` | `make ... 2>&1 \| tail -40` 把退出码吞了 | 改为落 `build.log` + 显式判错 |
| 2 | `phy-mtk-xsphy.c` 报 `-Werror,-Wformat` | **vendor 代码里有真的格式化 bug**：把 `struct regmap *` 传给 `%u`，老 clang 不报 | `-d WERROR` + `-Wno-format*` |
| 3 | `clk-pll.h` 里 `mtk_pll_div_table` 重复定义 | vendor 的 `clk-pll.h` 遮蔽了上游 API，而 `clk-mt6765.c` 等上游驱动还在编 | 关掉除 6895 以外的所有 `CONFIG_COMMON_CLK_MT*` |
| 4 | 输出过长看不到错误 | 同上 | 落日志 + `grep error:` 摘要 |
| 5 | `ERROR: modpost: Section mismatches detected` | vendor 代码里 `__init` 函数被非 init 上下文调用，modpost 默认当错误 | `-e SECTION_MISMATCH_WARN_ONLY` |
| 6 | 同上仍失败 | `CONFIG_MODPOST_WARN` 不是 Kconfig 符号，是 make 变量；写进 `.config` 无效 | 加 `CONFIG_SECTION_MISMATCH_WARN_ONLY`（这个才是 Kconfig 符号） |

## 复现

```bash
gh workflow run vendor-modules.yml
gh run download <run-id> -n vendor-modules -D .
```

## 已知限制

1. **`SECTION_MISMATCH_WARN_ONLY` 掩盖了真实问题**：vendor 代码里确实存在 init 段误用，这在真实设备上可能表现为内存被回收后仍被调用。上机前应逐个排查这些 warning。
2. **module 签名 / vermagic**：产出的模块 `vermagic` 是本次构建的（`7.3.0-...`），与实机 `5.10.246` 不同——这正是要替换 `vendor_dlkm` 的原因。
3. **缺 `ext_params` 类的设备专属数据**：xaga 的 vendor 模块里是 xaga 的面板/传感器参数，Z8 的需要用我们提取的（见 [panel-driver.md](panel-driver.md)）。
