# 外设落地调研：面板 / 触摸 / 电源

调研对象：Linux 7.3 主线（v7.3 tag）。流水线 `.github/workflows/peripheral-survey.yml`，run `50220941655`。
原始结果：[survey 输出](#附-原始调研输出)（见文末）。

## 一、面板：nt36672c（Z8 是 120Hz）

主线 `drivers/gpu/drm/panel/` 里 Novatek 面板只有四款：

| 驱动 | 分辨率/刷新 | compatible |
|---|---|---|
| `panel-novatek-nt36523.c` | 其它尺寸 | `novatek,nt36523` |
| `panel-novatek-nt36536.c` | 其它尺寸 | — |
| `panel-novatek-nt36672a.c` | 1080x2400 类 | `novatek,nt36672a` |
| `panel-novatek-nt36672e.c` | **1080x2408@60Hz**（658 行，`.compatible = "novatek,nt36672e"`） | `novatek,nt36672e` |

**Z8 的 `PD2314,hx,nt36672c,vdo,120hz` 没有对应驱动。**

`nt36672e` 驱动结构（读自 v7.3）：

```c
static const struct drm_display_mode nt36672e_1080x2408_60hz = { ... };
static const struct panel_desc nt36672e_panel_desc = {
    .display_mode = &nt36672e_1080x2408_60hz,
    .init_sequence = nt36672e_1080x2408_60hz_init,
    .panel_name = "nt36672e fhd plus panel",
};
static const struct of_device_id nt36672e_of_match[] = {
    { .compatible = "novatek,nt36672e", .data = &nt36672e_panel_desc },
};
```

**改法（最小可行）**：复制 `panel-novatek-nt36672e.c` 为 `panel-novatek-nt36672c.c`，加：

1. 新 compatible `novatek,nt36672c`（对应 Z8 面板）
2. 一个 `1080x2400@120Hz` 的 `drm_display_mode`
3. **初始化序列** —— 这是唯一拿不到的部分：vivo 的 panel init code 在私有内核里。
   可行替代：先用 nt36672e 的 init 序列点亮（大概率能出图，但颜色/时序未必准），再逐步按实机对比修正。

风险：`vdo`（video mode）与 `cmd` 模式的 DSI 配置不同，要在 DT 的 `dsi` 节点里设 `MIPI_DSI_MODE_VIDEO`。

## 二、触摸：主线驱动用不了

主线只有一个 Novatek 触摸驱动：`drivers/input/touchscreen/novatek-nvt-ts.c`（349 行）。

| 项 | 主线驱动 | Z8 实机（dtbo 实测） |
|---|---|---|
| 总线 | **i2c**（`struct i2c_driver`，`i2c_msg` 收发） | **SPI**（`spi-max-frequency = <0x927C00>` 9.6MHz） |
| compatible | `novatek,nt11205-ts`、`novatek,nt36672a-ts` | `novatek,NVT-ts-spi-v2` |
| 协议 | 触摸数据在 reg `0x00`，参数块在 `0x78` | nt36xxx 家族的命令协议（`0x01`/`0x02`/`0x20`…） |
| 目标机型 | Acer Iconia One 7（NT11205） | iQOO Z8（IC number `0x51`） |

**结论：主线驱动无法通过"加个 compatible 别名"复用到 Z8。** 总线不同、协议不同。

正确路线：移植 Novatek 的 out-of-tree `nt36xxx` 驱动（GPL，MTK 设备树里普遍在用）。
实机 DT 里的关键参数（已从 dtbo 提取）：

```
reset gpio = 3
irq   gpio = 135 (0x87)
spi-max-frequency = 9,600,000
IC number = 0x51
pinctrl: pmx_ts_active / pmx_ts_suspend / pmx_ts_pre_active
```

## 三、电源：bq28z610 能用主线

- 主线 `drivers/power/supply/bq27xxx_battery.c`，binding `power/supply/bq27xxx.yaml` 收录 `ti,bq28z610`
- 实机 DT：`bq28z610@55` 挂在 **i2c9**，`clock-frequency = 100000`，地址 `0x55`
- 实机还有 `nvmem-cells`（state-of-charge）和 vivo 私有的 `vivo,shutdown-support`、`vivo,bat-capacity-mah = <0x997>`（2455mAh？实际应为电芯容量）

**改法**：DT 里保留 `ti,bq28z610`，删掉 vivo 私有属性，`nvmem-cells` 指向自己的 nvmem 节点（没有就删）。充电 IC 那一串（`sc,8510`、`ktd3136`、`dw9800*`）先全删，用 `simple-battery` 兜底。

已写成 DT 片段：[dts/z8/z8-minimal.dtsi](../dts/z8/z8-minimal.dtsi)。

## 四、编译验证

`z8-minimal.dtsi` 已挂进 `.github/workflows/board-build.yml`，run `50221597491` **success**：

- 预处理 2,630 行
- 编译产物 `z8-board.dtb` **66,613 字节**（比不含外设时 +646 字节）
- 只有 `avoid_default_addr_size` 一类告警，无错误

说明 `&i2c9 { bq28z610@55 { ... } }` 这个引用在 xaga 的平台 DTS 里是成立的。

## 优先级（仍是这个顺序）

1. **面板**：改 nt36672e 驱动 → 新 compatible + 120Hz 模式 + 先用 e 的 init 序列
2. **触摸**：移植 nt36xxx（SPI 版），参数用上面的实机值
3. **电源**：已就绪，直接编

---

## 附：原始调研输出

```
panel 目录里含 nt36 的文件：panel-novatek-nt36523.c / nt36536.c / nt36672a.c / nt36672e.c
触摸驱动：novatek-nvt-ts.c（binding 仅 novatek,nt11205-ts 与 novatek,nt36672a-ts）
电源驱动：bq27xxx_battery.c / bq27xxx_battery_i2c.c / bq27xxx_battery_hdq.c
```
