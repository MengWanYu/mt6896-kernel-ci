# Z8 板级映射：哪些照搬、哪些重写

方法：Z8 的硬件描述分两半——
- **平台基座**来自 `vendor_boot` 里的 DTB（`model = "MT6895"`），对应 xaga 树的 `mediatek/mt6895*.dtsi` 平台部分；
- **板级外设**来自 `dtbo.img` 反编译的 overlay（`dts/z8/z8-overlay.dts`，1,134 个节点）。

所以真正要比的是**板级外设**这一层。

## 结果（compatible 级）

| 项 | 数量 |
|---|---:|
| Z8 overlay 里的 compatible | **48** |
| xaga 板级 DTS 里的 compatible | 1,495 |
| **两边都有** | **11** |
| **仅 Z8 有** | **37** |

明细：[board-compat-diff.md](board-compat-diff.md)；节点级：[board-node-diff.md](board-node-diff.md)。

## 两边都有的 11 个（可照搬，核对硬件型号即可）

`mediatek,camera_eeprom`、`mediatek,imgsensor`、`mediatek,seninf`、`mediatek,disp-leds`、`mediatek,irtx-pwm`、`mediatek,vibrator`、`richtek,rt5512`、`regulator-fixed`、`mediatek,mtk_svp_on_mtee_support`、`mediatek,mtk_sec_video_path_support`、`mediatek,md1_sim1_hot_plug_eint-eint`

这 11 个基本覆盖了相机链路、背光、红外、双卡热插拔、安全视频路径——**都是平台能力，不是外设型号**。

## 仅 Z8 有的 37 个（真正要处理的）

### A. vivo 私有电源/电池栈（12 个，工作量最大）

```
vivo,battery          vivo,battery_id      vivo,charge
vivo,charger-monitor-v2                    vivo,fg-common
vivo,fuelsummary      vivo,meter           vivo,power_supply_lite
vivo,vfcs-core        vivo,mobile_event
vivo,lra_scenes_aw8697                     vivo,touch-panel-module
```

这是一整套 vivo 自研的充电/电量/计量框架，公开源码里没有。**不建议逆向**，建议用通用 `power_supply` 子系统 + 简化 DT 替代（先丢掉快充，只求能充电能报电量）。

### B. 触摸（2 个）

| compatible | 上游候选 | 状态 |
|---|---|---|
| `novatek,NVT-ts-spi-v2` | 主线 `drivers/input/touchscreen/novatek-nvt-ts.c` | **待核实**是否支持 SPI v2 时序 |
| `vivo,ts-spi` / `vivo,touch-panel-module` | vivo 包装层 | 必须删掉或用上游替代 |

### C. 充电 IC / 电量计 / LED（7 个）

| compatible | 器件 | 上游候选 |
|---|---|---|
| `ti,bq28z610` | TI 电量计 | 主线 `bq27xxx_battery` 系列有 BQ28Z610 支持，**待核实** |
| `sc,8510` | Southchip 充电 IC | out-of-tree，厂商有开源驱动 |
| `ktd3136` | Kinetic LED 驱动 | 需自写（主线有 ktd2692，不同型号） |
| `SM5109` | 未知（无厂商前缀） | 待查 |
| `mediatek,dw9781c` | Dialog 电源 | MTK vendor 代码，xaga 树里可能有不同版本 |
| `mediatek,dw9800vpd2314` | Dialog，带 Z8 项目代号 | 同上，设备专属 |
| `mediatek,ocp81373` | OCP 充电 IC | 待查 |

### D. NFC（3 个）

`sec-nfc`、`mediatek,sn100`、`mediatek,sn100-spi` —— NXP SN100，主线有 `nxp-nci` 驱动，但 MTK 这条 SPI 通路要自己接。

### E. 显示面板（1 个）

`PD2314,hx,nt36672c,vdo,120hz` —— Novatek NT36672C，120Hz。主线有 `panel-novatek-nt36672c` 系列，**待核实**是否支持这个具体变体（`vdo` 模式、120Hz 时序）。

### F. 指纹（1 个）

`mediatek,fingerprint` —— vivo 私有框架，公开源码无。指纹属于"最后再做的功能"，可先禁用。

### G. 异常项（2 个，需核实）

`qcom,pm8008-chip`、`qcom,pm8008-regulator` —— Z8 是 MTK 平台，却引用了高通 PMIC 的 compatible。大概率是 vivo BSP 里复用了别家代码的残留节点。**要核实这些节点是否真的被驱动匹配**，如果只是 DT 残留，直接删。

## 结论

- **可照搬**：11 个平台级节点
- **必须重写或替代**：37 个里，12 个 vivo 私有栈 + 7 个充电 IC + 3 个 NFC + 1 面板 + 1 指纹 + 2 个异常项
- **优先级**：面板（能看见）> 触摸（能用）> 充电/电量（能充）> NFC/指纹（最后）

## 下一步

把 37 个 compatible 逐个拿到 Linux 7.3 主线源码里 grep，确认上游是否有现成驱动——这是 gap-analysis 的输入。

## 附录：板级文件在 xaga 树里的编译验证

流水线 `.github/workflows/board-build.yml`（run `50176625903`，success）：

1. 稀疏克隆 xaga 树的 `arch/arm64/boot/dts/vendor` 与 `include`
2. 以 `xaga.dts` 为骨架，替换 `model`/`compatible` 为 Z8（`PD2314`）生成 `z8-board.dts`
3. 用 `aarch64-linux-gnu-gcc -E` 预处理（2,611 行）+ `dtc` 编译

结果：**`z8-board.dtb` 65,967 字节，编译通过**（只有 `avoid_unnecessary_addr_size` 一类告警）。

意义：Z8 的板级文件能够直接挂在 xaga 的 MT6895 平台 DTS 上编译——证明「平台层照搬 + 板级改写」这条路在
构建层面是通的，不需要重写整个 DTS 体系。
