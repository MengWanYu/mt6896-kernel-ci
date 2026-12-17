# 移植地图：vivo 模块 → xaga 7.3 源码

目标：回答一个问题——**把 xaga（MT6895）的 android18-7.3 社区树拿过来，vivo 那 490 个模块里有多少能直接找到对应源码？**

数据来源：
- vivo 模块清单：`docs/module-inventory.txt`（490 条，来自实机 `vendor_dlkm`）
- xaga 树：`xaga-android18-7-3-devs/...mt6895-android18-7.3` 分支 `android18-7.3`，文件清单 97,000+ 条
- 流水线：`.github/workflows/map.yml`，run `50102416456`；完整结果 `docs/driver-map.md`

## 结论

| 匹配方式 | 命中 | 说明 |
|---|---:|---|
| 同名源文件（`<模块名>.c`） | **190 / 490** | 强信号：xaga 树里确实有同名驱动源码 |
| 同名目录 | 38 / 245（去重后） | MTK 按子系统归档，同名目录少，此项偏低不代表缺失 |
| 完全找不到 | **16** | 见下方缺口清单 |

**判断：平台层（CPU/GPU/相机/连接/电源/CCCI 等）在 xaga 树里基本齐备；真正的缺口集中在触摸、NFC、ToF 和 vivo 自有模块。**

## 真实缺口（16 个，无同名源文件也无同名目录）

| 模块 | 推断用途 | 归属 |
|---|---|---|
| `gf3956.ko`、`gf9578.ko` | Goodix 触摸屏 | 外设，需上游驱动或自写 |
| `gt9772h.ko`、`gt9896s.ko` | Goodix 触摸屏（另一颗） | 同上 |
| `sn100.ko` | NXP SN100 NFC | 上游有 `nxp-nci`，可改 |
| `tmf8801.ko` | ams TMF8801 ToF 传感器 | 上游有 `drivers/iio/proximity`，可改 |
| `frs.ko`、`met.ko` | MTK 内部（帧率同步 / 事件追踪） | 平台私有，可先不移植 |
| `elliptic-ultrasound.ko` | 超声指纹相关 | vivo/供应商私有 |

## vivo 自有模块（需要重写或放弃，不能从 xaga 树直接搬）

看名字就能识别出这批是 BBK/vivo 自己的东西：

- `bbklog_enable.ko` —— BBK（步步高）日志开关
- `c2k_usb*.ko`（5 个）—— vivo 的 USB 复用
- `fp_dispatch_event.ko`、`fp_id.ko`、`fpsgo.ko` —— 指纹分发/ID/调频
- `dw9800vpd2314.ko` —— 带 Z8 项目代号（PD2314）的电源 IC 专属版本
- `board_temp.ko`、`charger_cooling.ko`、`backlight_cooling.ko` —— vivo 热管理策略

这批模块的特点是：**只做设备策略，不涉及 MTK IP 的内部时序**，所以多数可以用上游驱动 + 自己的 DT 配置替代，不需要逆向。

## 平台层可直接复用的例子

```
ak7314.ko   -> drivers/misc/mediatek/lens/vcm/v4l2/ak7314/ak7314.c
ak7375c.ko  -> drivers/misc/mediatek/lens/vcm/v4l2/ak7375c/ak7375c.c
bt_drv_6895.ko -> drivers/misc/mediatek/connectivity/... （MT6895 平台同名）
mali_kbase_mt6895_r38.ko -> xaga 树里是 r54，版本不同需降级或改驱动
```

⚠️ GPU 注意：实机是 **mali r38**，xaga 7.3 树是 **r54**。Mali 的用户态 `libmali` 与内核驱动版本强绑定，跨版本要么把用户的 `libmali` 也换掉（xaga 组织有 `android_device_xiaomi_libmali-r54` 仓库），要么把内核驱动降回 r38。

## 下一步

1. 用 `target=xaga` 在云端编 xaga 的 7.3 树，先确认这棵树本身能构建（与移植无关，但排除工具链风险）
2. 把 190 个同名命中的模块逐个对 `Kconfig`/`Makefile` 确认是否真的能编进 7.3
3. 触摸/NFC/ToF 三条线走上游驱动路线，以实机 dtbo 里的寄存器/中断/供电参数为准
