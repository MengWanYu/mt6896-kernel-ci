# compatible 级对比：Z8 实机 vs xaga 7.3 板级 DTS

- xaga 板级 DTS 文件：89 个
- Z8 overlay 的 compatible（拆分后）：**48**
- xaga 板级 DTS 的 compatible（拆分后）：**1495**
- **两边都有：11**
- **仅 Z8 有：37**

## 两边都有（xaga 树里已有对应节点/驱动，照搬后核对硬件型号）

### (无厂商前缀)
- `regulator-fixed` — xaga: aristotle_mt6895_camera_v4l2.dtsi, cust_mt6983_alpha_camera_v4l2.dtsi

### mediatek
- `mediatek,camera_eeprom` — xaga: aristotle_mt6895_camera_v4l2.dtsi, cust_mt6853_camera.dtsi
- `mediatek,disp-leds` — xaga: aristotle-mt6895.dtsi, plato-mt6895.dtsi
- `mediatek,imgsensor` — xaga: cust_mt6873_camera_v4l2.dtsi, cust_mt6895_alpha_camera_v4l2.dtsi
- `mediatek,irtx-pwm` — xaga: mt6879.dts, mt6893.dtsi
- `mediatek,md1_sim1_hot_plug_eint-eint` — xaga: plato.dtsi, xaga.dtsi
- `mediatek,mtk_sec_video_path_support` — xaga: aristotle-mt6895.dtsi, plato-mt6895.dtsi
- `mediatek,mtk_svp_on_mtee_support` — xaga: aristotle-mt6895.dtsi, plato-mt6895.dtsi
- `mediatek,seninf` — xaga: aristotle_mt6895_camera_v4l2.dtsi, cust_mt6873_camera_v4l2.dtsi
- `mediatek,vibrator` — xaga: k6895v1_64.dts, k6983v1_64.dts

### richtek
- `richtek,rt5512` — xaga: k6895v1_64.dts, k6983v1_64.dts

## 仅 Z8 有（**这些是真正要处理的：找上游或自写**）

### (无厂商前缀)（3 个）
- `SM5109`
- `ktd3136`
- `sec-nfc`

### PD2314（1 个）
- `PD2314,hx,nt36672c,vdo,120hz`

### awinic（2 个）
- `awinic,aw86927_haptic`
- `awinic,aw87xxx_pa`

### mediatek（6 个）
- `mediatek,dw9781c`
- `mediatek,dw9800vpd2314`
- `mediatek,fingerprint`
- `mediatek,ocp81373`
- `mediatek,sn100`
- `mediatek,sn100-spi`

### novatek（1 个）
- `novatek,NVT-ts-spi-v2`

### qcom（2 个）
- `qcom,pm8008-chip`
- `qcom,pm8008-regulator`

### sc（1 个）
- `sc,8510`

### ti（1 个）
- `ti,bq28z610`

### vivo（20 个）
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

