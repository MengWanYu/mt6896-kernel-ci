# Z8 最小启动内核：配置、补丁、构建结果

流水线 `.github/workflows/z8-build.yml`，run **`50228993397`（success）**。

## 1. 最小启动配置片段

[configs/z8_minimal.config](../configs/z8_minimal.config)，与 xaga 的 `gki_defconfig` 合并：

| 类别 | 配置 |
|---|---|
| 标识 | `CONFIG_LOCALVERSION="-z8"` |
| 串口（无显示时唯一输出） | `SERIAL_8250`、`SERIAL_8250_CONSOLE`、`SERIAL_MTK` |
| 基础用户态 | `DEVTMPFS`、`DEVTMPFS_MOUNT` |
| 电源 | `POWER_SUPPLY`、`BATTERY_BQ27XXX`、`BATTERY_BQ27XXX_I2C`、`SIMPLE_BATTERY` |
| 显示 | `DRM`、`DRM_MIPI_DSI`、`DRM_PANEL_NOVATEK_NT36672E` |
| 显式排除 | Mali / MTK camera / vivo 私有充电（构建时断言不存在） |

## 2. 面板驱动补丁

[patches/0001-panel-novatek-nt36672c.patch](../patches/0001-panel-novatek-nt36672c.patch)（67 行）：

- 新增 `nt36672c_z8_1080x2400_120hz` 显示模式（1080x2400@120Hz，video mode）
- 新增 `nt36672c_z8_panel_desc`，compatible `novatek,nt36672c`
- **初始化序列复用 NT36672E 的**（vivo 的 36672c init code 在私有内核里，拿不到）

流水线里 `git apply` 成功，编译通过。

## 3. 构建结果

| 项 | 值 |
|---|---|
| `kernel.release` | **`7.3.0-z8-ge952658b78ef-dirty`** |
| `Image.gz` | **14,969,028 字节** |
| artifact | `z8-kernel`，31,990,935 字节（含 Image、System.map、.config） |
| 断言 | ✅ 版本号含 `z8`、✅ 面板驱动启用、✅ bq27xxx 启用 |

## 4. 这一版能做到什么、不能做到什么

**能**：证明「Z8 的配置片段 + 面板驱动补丁 + xaga 7.3 树」三者可以无冲突地编出一个带标识的内核镜像。

**不能**：

1. **不能直接开机** —— 这只是核心内核（GKI defconfig），xaga 的 vendor 驱动（Mali、camsys、gen4g 连接、触摸）都没编进去；要开机还需要 vendor 模块 + 正确的 DTBO。
2. **面板可能不亮** —— 用的还是 36672E 的初始化序列，与 36672C 未必一致；先用 60Hz 模式试更稳。
3. **触摸完全没接** —— 主线 novatek 驱动是 i2c/NT11205，Z8 是 SPI/nt36xxx，必须移植 out-of-tree 驱动（见 [peripheral-plan.md](peripheral-plan.md)）。

## 5. 踩过的两个坑（已固化进流水线）

1. **`The source tree is not clean`**：`merge_config.sh` 会把 `.config` 写进源码树，随后 `O=` 构建就报错。解决：合并后把 `.config` 拷到工作区并 `rm` 掉源码树里那份。
2. **补丁里 `htotal` 少了前面的点**：`htotal =` 被当成未声明标识符。已修正。

## 6. 复现

```bash
gh workflow run z8-build.yml
# 或本地等价：# 取 xaga 树 → git apply patches/*.patch → merge_config → 用 clang-18 编 Image.gz
```
