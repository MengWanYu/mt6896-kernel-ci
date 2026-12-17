# Z8 板级 compatible 的上游支持情况（Linux 7.3）

- Z8 板级独有 compatible：**37**
- **主线 bindings 有：1**
- 主线无：15
- vivo 私有：21

## 主线有 bindings（可走上游驱动，只需适配 DT 参数）

| compatible | 对应 binding |
|---|---|
| `ti,bq28z610` | `power/supply/bq27xxx.yaml` |

## 主线没有（需要厂商驱动或自写）

- `SM5109`
- `awinic,aw86927_haptic`
- `awinic,aw87xxx_pa`
- `ktd3136`
- `mediatek,dw9781c`
- `mediatek,dw9800vpd2314`
- `mediatek,fingerprint`
- `mediatek,ocp81373`
- `mediatek,sn100`
- `mediatek,sn100-spi`
- `novatek,NVT-ts-spi-v2`
- `qcom,pm8008-chip`
- `qcom,pm8008-regulator`
- `sc,8510`
- `sec-nfc`

## vivo 私有（公开源码不存在，必须替代或禁用）

- `PD2314,hx,nt36672c,vdo,120hz`
- `vivo,battery`
- `vivo,battery_id`
- `vivo,charge`
- `vivo,charger-monitor-v2`
- `vivo,fg-common`
- `vivo,fuelsummary`
- `vivo,lra_scenes_aw8697`
- `vivo,meter`
- `vivo,mobile_event`
- `vivo,power_supply_lite`
- `vivo,touch-panel-module`
- `vivo,ts-spi`
- `vivo,vfcs-core`
- `vivo,vfcs-fchg`
- `vivo,vfcs-pi`
- `vivo,vfcs-sc8571-0`
- `vivo,vfcs-sc8571-1`
- `vivo,vivo-audio-ktv`
- `vivo,vivo-soc-codec`
- `vivo,wls-system-control`
