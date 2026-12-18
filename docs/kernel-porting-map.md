# 内核侧移植地图（iQOO Z8 → Linux 7.3）

这份文档把前面所有调查收敛成一条可执行的路线。所有结论都有对应的 run / 文件作证。

## 0. 一句话结论

**平台层可移植，设备层要重写，vivo 私有栈（快充/相机调优/指纹）是真正的天花板——而这三样恰好是最难替代的部分。**

## 1. 已经确证的事实

| 事实 | 证据 |
|---|---|
| vivo 公开源码 = 纯 ACK 5.10.233，零设备代码 | [vivo-vs-ack.md](vivo-vs-ack.md)（70,933 文件逐个 sha 比对） |
| 实机内核 5.10.246，490 个 vendor_dlkm 模块 + 274 个 ramdisk 模块 | [module-inventory.txt](module-inventory.txt)、[module-symbol-census.md](module-symbol-census.md) |
| Z8 的 DTB 自称 `model = "MT6895"`，与 xaga 同平台 | [device-facts.md](device-facts.md) |
| `vendor_boot` 的 ramdisk 里有 274 个未剥符号的模块 | 本仓库 `data/z8-module-symbols.json.gz` |
| 面板驱动是独立模块 `panel_hx_nt36672c_vdo_pd2314.ko`，388 条 init 序列可提取 | [panel-driver.md](panel-driver.md) |
| 符号矩阵：**0 个模块"缺太多"**，189 个缺 ≤10 个符号 | [symbol-compat.md](symbol-compat.md) |
| xaga 7.3 树 = 上游 7.3 + 7,060 个 vendor 文件，只删了 6 个上游文件 | [upstream-vs-xaga.md](upstream-vs-xaga.md) |
| xaga 树能在标准 runner 上从零编出 `Image.gz` | [build-matrix.md](build-matrix.md)（run `50113699311`） |
| **能自己产出整套 vendor 模块：539 个 / 492 MB** | [vendor-modules-build.md](vendor-modules-build.md)（run `50313110594`） |
| Z8 最小配置 + 面板补丁能编出带标识的内核 | [z8-minimal-build.md](z8-minimal-build.md)（run `50274596710`） |

## 2. 分三层看工作量

### 2.1 平台层（MTK 公共代码）—— 可直接搬

`drivers/misc/mediatek` 3,877 个文件、`drivers/clk`、`drivers/regulator`、`drivers/thermal`、`drivers/interconnect`……

- 符号矩阵显示这批模块缺失的都是 5.10→7.3 的 API 改名（`printk`→`_printk`、arm64 caps 重构、CFI）
- **有源码**（xaga 树里就是源码），所以都是机械修复

### 2.2 设备层（板级）—— 要重写，但已经拿到全部原料

| 内容 | 来源 | 状态 |
|---|---|---|
| 设备树 | 实机 dtbo 反编译 → `dts/z8/z8-overlay.dts`（1,134 节点） | ✅ 可逐字节重建 |
| 平台 DTB | `vendor_boot` 内嵌 DTB → `dts/z8/mt6895-base.dts` | ✅ 可逐字节重建 |
| 外设清单 | 48 个 compatible（11 个 xaga 已有 / 37 个要处理） | ✅ [board-mapping.md](board-mapping.md) |
| 面板驱动 | 388 条 init 序列 + 模式 | ✅ 编译通过 |
| 电量计 | `ti,bq28z610` 走主线 `bq27xxx` | ✅ 已进最小配置 |

### 2.3 vivo 私有栈 —— 真正的天花板

| 子系统 | 模块 | 为什么难 | 结论 |
|---|---|---|---|
| 快充 | `vivo,vfcs-*`（4 组）、`sc8510`、`dw9800vpd2314` | 协议私有，但**充电 IC 有公开手册**，寄存器可抓 | **可做**，放弃原厂功率、改做健康充电 |
| 触摸 | `vivo_ts.ko` **8.8 MB / 2,544 个导出符号** | 是一整套框架，不是单驱动 | **不移植框架**，按 Novatek 协议写简化驱动（~5k 行） |
| 相机 | `mtk-cam-isp.ko` 2.6 MB 等 20 个模块共 **8.69 MB** | 内核栈可借 xaga 的，sensor 配置要自备 | **可借**，成功率取决于 sensor 匹配 |
| 指纹 | `fp_dispatch_event.ko` 33 KB | 驱动小，但匹配在 **TEE trustlet**（签名墙） | **低成功率**，先禁用 |
| 显示 | `panel_hx_nt36672c_vdo_pd2314.ko` | 已解决 | ✅ |

## 3. 执行顺序（每步都有验证手段）

| 阶段 | 做什么 | 验证 | 需要真机 |
|---|---|---|---|
| **P1** | 最小内核 + 面板驱动 | `Image.gz` 编译通过 ✅ | ❌ |
| **P2** | 编整套 vendor 模块 | `.ko` 产出数量与大小 | ❌ |
| **P3** | 打包 boot / vendor_boot / vendor_dlkm / dtbo | 四件套齐全、AVB 处理 | ❌ |
| **P4** | 首次启动，抓串口 / pstore | 有没有 kernel log | ✅ |
| **P5** | 点亮屏幕 | 亮/不亮，1 秒得答案 | ✅ |
| **P6** | 触摸（Novatek 简化驱动） | 手指 | ✅ |
| **P7** | 充电（寄存器抓取 → 最小驱动） | 电流表 | ✅ |
| **P8** | 相机（借 xaga 栈） | 能出图 | ✅ |
| **P9** | 指纹 | 能用 | ✅ |

## 4. 三条硬约束（不要自欺）

1. **不是刷个 boot.img**：GKI 的 `vermagic` 让 `vendor_dlkm` 的 490 个模块全部失效，四个分区要一起换。
2. **7.3 不带来任何新功能**：vivo 自己就给 Z8 发过 Android 15 的 5.10 内核——系统升级与内核版本无关。做 7.3 是技术价值，不是功能收益。
3. **符号矩阵不等于可行性**：它衡量"符号可得性"，不解决源码缺失。`vivo_ts.ko` 那种没源码的模块，矩阵帮不上。

## 5. 现有产物清单

```
dts/z8/            平台 DTB + 设备 overlay（均与实机逐字节一致）
configs/           z8_minimal.config（与 gki_defconfig 合并可用）
patches/           0001-panel-novatek-nt36672c.patch（388 条真实 init 序列）
data/              z8-module-symbols.json.gz（274 模块的导入/导出符号）
tools/             panel_init_extract.py、module_census.py、module_compat.py、push_via_api.py
docs/              14 篇调查报告
.github/workflows/ 11 条流水线
```
