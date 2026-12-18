# Z8 vendor 模块符号普查

- 模块数：**274**，合计 **50.8 MB**
- 导出符号（去重）：**20032**
- 说明：ramdisk 里 545 个 `.ko` 条目去重后是 **274 个**（两个安装路径各一份）

## 按类别

| 类别 | 模块数 | 体积 | 导出符号 |
|---|---:|---:|---:|
| camera | 5 | 0.5 MB | 204 |
| display | 8 | 6.9 MB | 1767 |
| touch/input | 2 | 8.7 MB | 2545 |
| charging/power | 28 | 4.9 MB | 1560 |
| vibrator/haptic | 4 | 0.5 MB | 49 |
| audio | 3 | 0.2 MB | 177 |
| connectivity | 11 | 8.4 MB | 6052 |
| storage | 7 | 0.9 MB | 203 |
| usb | 10 | 0.4 MB | 96 |
| modem/ccci | 16 | 3.6 MB | 1733 |
| security/tee | 5 | 0.3 MB | 172 |
| thermal/perf | 14 | 0.7 MB | 149 |
| sensor | 1 | 0.0 MB | 15 |
| other | 160 | 14.9 MB | 5505 |

## 最大的 30 个模块

| 模块 | 大小 | 导出 | 导入 | DT alias |
|---|---:|---:|---:|---|
| `vivo_ts.ko` | 8883 KB | 2544 | 303 | samsung,y761 |
| `mediatek-drm.ko` | 5554 KB | 1602 | 538 | mediatek,mt6983-disp-tdshp |
| `wlan_drv_gen4m_6895.ko` | 5289 KB | 3980 | 362 |  |
| `mac80211.ko` | 1998 KB | 1014 | 310 |  |
| `cfg80211.ko` | 1949 KB | 956 | 185 |  |
| `conninfra.ko` | 1088 KB | 753 | 185 |  |
| `mdp_drv_mt6895.ko` | 920 KB | 574 | 220 |  |
| `mtk-mml.ko` | 903 KB | 267 | 215 | mediatek,mt6983-mml |
| `ccci_md_all.ko` | 902 KB | 361 | 182 |  |
| `mt6375-battery.ko` | 664 KB | 185 | 112 | mediatek,mt6375-gauge |
| `tcpc_class.ko` | 620 KB | 845 | 92 |  |
| `ccci_dpmaif.ko` | 585 KB | 179 | 118 |  |
| `bt_drv_6895.ko` | 562 KB | 214 | 197 |  |
| `fmradio_drv_connac2x.ko` | 533 KB | 287 | 113 |  |
| `panel_common.ko` | 528 KB | 11 | 46 | samsung,amb678zy01-s6e3hc2,cmd |
| `vfcs-core.ko` | 494 KB | 37 | 95 |  |
| `vivo-chg-cms.ko` | 494 KB | 25 | 125 |  |
| `gps_drv_dl_v050.ko` | 487 KB | 487 | 110 |  |
| `zram.ko` | 445 KB | 96 | 202 |  |
| `mtk-cmdq-drv-ext.ko` | 423 KB | 372 | 135 |  |
| `vivo-chg-mcu.ko` | 420 KB | 17 | 113 |  |
| `vis_display.ko` | 416 KB | 195 | 76 | novatek,vis-display |
| `panel_hx_nt36672c_vdo_pd2314.ko` | 408 KB | 10 | 42 | PD2314,hx,nt36672c,vdo,120hz |
| `mcDrvModule.ko` | 377 KB | 220 | 138 |  |
| `mtu3.ko` | 370 KB | 133 | 150 | mediatek,mt8173-mtu3 |
| `vivo-chg-mcu-db.ko` | 351 KB | 28 | 91 |  |
| `vivo-wls-rx-p9415.ko` | 332 KB | 74 | 66 |  |
| `ufs-mediatek-mod.ko` | 326 KB | 115 | 215 |  |
| `mrdump.ko` | 322 KB | 485 | 94 |  |
| `vivo-wls-rx-cps4041.ko` | 319 KB | 69 | 70 |  |

## 有 DT alias 的模块（能被设备树匹配的驱动）

- `8250_mtk.ko` → `mediatek,mt6577-uart`
- `clk-disable-unused.ko` → `mediatek,clk-disable-unused`
- `clkbuf.ko` → `mediatek,clock_buffer`
- `emi-mpu-v2.ko` → `mediatek,mt6983-emimpu`
- `emi-mpu.ko` → `mediatek,common-emimpu`
- `emi-slb.ko` → `mediatek,common-emislb`
- `extcon-mtk-usb.ko` → `mediatek,extcon-usb`
- `fan53870.ko` → `onsemi,fan53870`
- `i2c-mt65xx.ko` → `mediatek,mt2712-i2c`
- `iommu_secure.ko` → `mediatek,common-disp-iommu-bank1`
- `leds-mtk-disp.ko` → `mediatek,disp-leds`
- `leds-mtk-pwm.ko` → `mediatek,pwm-leds`
- `mediatek-drm-gateic.ko` → `mediatek,mtk-drm-gateic-drv-rt4801h`
- `mediatek-drm-panel-drv.ko` → `mediatek,mtk-drm-panel-drv-dbi`
- `mediatek-drm.ko` → `mediatek,mt6983-disp-tdshp`
- `mmqos-mt6895.ko` → `mediatek,mt6895-mmqos`
- `mt6315-regulator.ko` → `mediatek,mt6315_3-regulator`
- `mt6375-adc.ko` → `mediatek,mt6375-adc`
- `mt6375-auxadc.ko` → `mediatek,mt6375-auxadc`
- `mt6375-battery.ko` → `mediatek,mt6375-gauge`
- `mt6375-charger.ko` → `mediatek,mt6375-chg`
- `mt6375.ko` → `mediatek,mt6375`
- `mt6685-core.ko` → `mediatek,mt6685`
- `mtk-cqdma.ko` → `mediatek,mt6765-cqdma`
- `mtk-dvfsrc-regulator.ko` → `mediatek,mt8183-dvfsrc`
- `mtk-emi.ko` → `mediatek,mt8183-dvfsrc`
- `mtk-mmc.ko` → `mediatek,mt8135-mmc`
- `mtk-mml.ko` → `mediatek,mt6983-mml`
- `mtk-pm-domain-disable-unused.ko` → `mediatek,scpsys-disable-unused`
- `mtk-pmic-keys.ko` → `mediatek,mt6359p-keys`
- `mtk-pmic-wrap.ko` → `mediatek,mt6323`
- `mtk-spmi-pmic-adc.ko` → `mediatek,mt6363-auxadc`
- `mtk-spmi-pmic.ko` → `mediatek,mt6315`
- `mtk-uart-apdma.ko` → `mediatek,mt6577-uart-dma`
- `mtk_battery_oc_throttling.ko` → `mediatek,mt6359p-battery_oc_throttling`
- `mtk_charger_framework.ko` → `vivo-del-mediatek,charger`
- `mtk_chg_type_det.ko` → `vivo-del-mediatek,mtk_ctd`
- `mtk_dynamic_loading_throttling.ko` → `mediatek,mt6359p-dynamic_loading_throttling`
- `mtk_low_battery_throttling.ko` → `mediatek,low_battery_throttling`
- `mtk_mdpm.ko` → `mediatek,mt6873-mdpm`
- `mtk_pbm.ko` → `mediatek,pbm`
- `mtk_pd_adapter.ko` → `vivo-del-mediatek,pd_adapter`
- `mtk_pd_charging.ko` → `vivo-del-mediatek,charger,pd`
- `mtk_pep.ko` → `vivo-del-mediatek,charger,pe`
- `mtk_pep20.ko` → `vivo-del-mediatek,charger,pe2`
- `mtk_pep40.ko` → `vivo-del-mediatek,charger,pe4`
- `mtk_wdt.ko` → `mediatek,mt2712-wdt`
- `mtu3.ko` → `mediatek,mt8173-mtu3`
- `nvmem_mtk-devinfo.ko` → `mediatek,devinfo`
- `panel-tianma-r66451-cmd-120hz-wa.ko` → `tianma,r66451,cmd,120hz`
- `panel_common.ko` → `samsung,amb678zy01-s6e3hc2,cmd`
- `panel_hx_nt36672c_vdo_pd2314.ko` → `PD2314,hx,nt36672c,vdo,120hz`
- `phy-mtk-ufs.ko` → `mediatek,mt8183-ufsphy`
- `phy-mtk-xsphy.ko` → `mediatek,xsphy`
- `pmic_lbat_service.ko` → `mediatek,mt6359p-lbat_service`
- `ps5170.ko` → `parade,ps5170`
- `pwm-mtk-disp.ko` → `mediatek,mt2701-disp-pwm`
- `reset-ti-syscon.ko` → `ti,syscon-reset`
- `rt5133-regulator.ko` → `richtek,rt5133`
- `rt6160-regulator.ko` → `richtek,rt6160`
- `rt_pd_manager.ko` → `mediatek,rt-pd-manager`
- `rtc-mt6685.ko` → `mediatek,mt6685-rtc`
- `sec-rng.ko` → `arm,sec-rng`
- `sn100.ko` → `mediatek,sn100`
- `sn100_spi.ko` → `mediatek,sn100-spi`
- `spi-mt65xx.ko` → `mediatek,mt2701-spi`
- `spmi-mtk-mpu.ko` → `mediatek,mt6895-spmi_pmif_mpu`
- `spmi-mtk-pmif.ko` → `mediatek,mt6853-spmi`
- `syscon-reboot-mode.ko` → `syscon-reboot-mode`
- `tcpc_mt6375.ko` → `mediatek,mt6375-tcpc`
- `usb_boost.ko` → `mediatek,usb_boost`
- `vfcs-bq25980.ko` → `vivo,vfcs-bq25980-0`
- `vfcs-pi.ko` → `vivo,vfcs-pi`
- `vfcs-sc8551.ko` → `vivo,vfcs-sc8551-0`
- `vfcs-sc8571.ko` → `vivo,vfcs-sc8571-0`
- `vfcs-smb1396.ko` → `vivo,vfcs-smb1396-0`
- `vis_display.ko` → `novatek,vis-display`
- `vivo-chg-batid.ko` → `vivo,battery_id`
- `vivo-chg-battery.ko` → `vivo,battery`
- `vivo-chg-bq25601d.ko` → `ti,bq25601d`
- `vivo-chg-bq2579x.ko` → `ti,bq2579x`
- `vivo-chg-bq25890h.ko` → `ti,bq25890h`
- `vivo-chg-charge.ko` → `vivo,charge`
- `vivo-chg-fuel_summary.ko` → `vivo,fuelsummary`
- `vivo-chg-meter.ko` → `vivo,meter`
- `vivo-chg-psl.ko` → `vivo,power_supply_lite`
- `vivo-chg-rt9467.ko` → `richtek,rt9467`
- `vivo-chg-switch-mp2762.ko` → `mps,mp2762`
- `vivo-fg-bq28z610.ko` → `ti,bq28z610`
- `vivo-swconv-max77932.ko` → `mi,max77932`
- `vivo-swconv-sc8510.ko` → `sc,8510`
- `vivo_mb.ko` → `vivo,mobile_event`
- `vivo_ts.ko` → `samsung,y761`
- `xhci-mtk-hcd.ko` → `mediatek,mtk-xhci-p1`
