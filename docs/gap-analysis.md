# 缺口分析：Z8 板级外设有没有现成上游驱动

方法：把 Z8 实机 dtbo 里 **37 个板级独有 compatible**，逐个到 Linux 7.3 主线的
`Documentation/devicetree/bindings/`（1,700+ 个 binding 文件）里做精确字符串检索。
流水线：`.github/workflows/gap-analysis.yml`，run `50172812864`；原始结果 [upstream-gap.md](upstream-gap.md)。

## 结论（先说难听的）

| 分类 | 数量 |
|---|---:|
| **主线 bindings 精确命中** | **1** |
| 主线没有该 compatible | 15 |
| vivo 私有（主线不可能有） | 21 |

**只有 1 个能靠精确匹配直接落到上游驱动上**：`ti,bq28z610` → `power/supply/bq27xxx.yaml`。

但"没精确命中"不等于"没有上游驱动"——下面分情况说清楚。

## 逐项判断

### ✅ 可直接用主线（1 个）

| compatible | 上游 |
|---|---|
| `ti,bq28z610` | `drivers/power/supply/bq27xxx_battery.c` + `bindings/power/supply/bq27xxx.yaml` |

改法：DT 里把 compatible 换成 `ti,bq28z610`、补 `monitored-battery`/`reg` 属性即可。

### ⚠️ 主线有同类驱动，但 compatible 字符串不同（可改名适配，**重点**）

| Z8 的 compatible | 主线对应 | 要做的事 |
|---|---|---|
| `novatek,NVT-ts-spi-v2` | `drivers/input/touchscreen/novatek-nvt-ts.c`（compatible `novatek,nvt-ts`） | 大概率需加一个 compatible 别名 + 核对 SPI v2 的时序/寄存器差异 |
| `sec-nfc` | `drivers/nfc/nxp-nci/`（`nxp,nxp-nci-i2c`） | 三星风格的 compatible，需确认底层是否同一颗 NXP 芯片 |
| `mediatek,sn100` / `mediatek,sn100-spi` | 同上（SN100 是 NXP PN 系列后继） | MTK 的 SPI 通路要自己接 |
| `ktd3136` | `drivers/leds/leds-ktd2692.c` 是类似器件 | 型号不同，需自写（LED 闪光是低风险模块） |

### ❌ 主线没有，需厂商驱动或自写（8 个）

| compatible | 说明 | 建议 |
|---|---|---|
| `awinic,aw86927_haptic` | AWINIC 触觉 IC | awinic 有开源驱动（out-of-tree），移植成本低 |
| `awinic,aw87xxx_pa` | AWINIC 音频功放 | 同上 |
| `sc,8510` | Southchip 充电 IC | 厂商有开源驱动 |
| `mediatek,dw9781c` | Dialog 电源 | 在 MTK vendor 树里，xaga 树可能有不同版本 |
| `mediatek,dw9800vpd2314` | Dialog，Z8 专属 | 同上，需按 dtbo 参数改 |
| `mediatek,ocp81373` | OCP 充电 IC | 待查厂商代码 |
| `SM5109` | 无厂商前缀，型号不明 | **先查清是什么器件**（可能是屏幕偏压 IC） |
| `mediatek,fingerprint` | vivo 指纹框架 | 先禁用，最后做 |

### 🟥 vivo 私有（21 个，主线不可能有）

`vivo,battery`、`vivo,battery_id`、`vivo,charge`、`vivo,charger-monitor-v2`、`vivo,fg-common`、
`vivo,fuelsummary`、`vivo,meter`、`vivo,power_supply_lite`、`vivo,vfcs-core`、`vivo,vfcs-fchg`、
`vivo,vfcs-pi`、`vivo,vfcs-sc8571-0`、`vivo,vfcs-sc8571-1`、`vivo,mobile_event`、
`vivo,lra_scenes_aw8697`、`vivo,ts-spi`、`vivo,touch-panel-module`、`vivo,vivo-audio-ktv`、
`vivo,vivo-soc-codec`、`vivo,wls-system-control`、`PD2314,hx,nt36672c,vdo,120hz`（面板）

这是一整套充电/电量/音频/无线充电/面板的 vivo 自研栈。**唯一正确做法是整段替换成通用子系统 + 简化 DT**，不要逆向。

### 🟨 异常项：`qcom,pm8008-chip` / `qcom,pm8008-regulator`

Z8 是 MTK 平台，DT 里却引用高通 PM8008 PMIC 的 compatible。大概率是 vivo BSP 合并别家代码时的残留节点，**需核实是否真的被 probe**；若无匹配驱动，直接删掉即可。

## 与模块层缺口的关系

模块层（490 个 `.ko`）里只有 16 个找不到 xaga 源码，看起来比这里乐观——因为**触摸/面板/指纹/充电这些不是模块，而是编进内核镜像的**，模块清单看不到它们，只有在 compatible 层才暴露出来。

两份缺口合起来才是完整的：

| 层 | 缺口数 | 典型项 |
|---|---:|---|
| 模块层（`.ko`） | 16 | gf3956/gt9896s 触摸、sn100 NFC、tmf8801 ToF |
| 板级 compatible | 37 | vivo 电源栈 21、充电 IC 8、面板 1、NFC 3、触摸 1 |

## 优先级建议

1. **面板**（能看见）：`PD2314,hx,nt36672c,vdo,120hz` —— 主线有 nt36672c 系列，先试改名适配
2. **触摸**（能用）：novatek 主线驱动 + 别名
3. **充电/电量**（能充）：先用 bq28z610 主线驱动顶上，vivo 快充栈整段丢掉
4. **NFC / 指纹 / 无线充**：最后做，可以先禁用
