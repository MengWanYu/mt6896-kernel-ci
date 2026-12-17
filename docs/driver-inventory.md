# vivo vendor_dlkm 模块清单（490 个）

来源：`vendor_dlkm.img`（实机提取，46,452,736 字节，**EROFS** 文件系统）。
解析方式：GitHub Actions 里 `erofs-utils` 提取，run `50100595304`。
完整清单：[module-inventory.txt](module-inventory.txt)。

## 1. 关键结论

| 项 | 值 |
|---|---|
| 模块总数 | **490** |
| 安装路径 | `lib/modules/5.10-gki/`（GKI 模块布局） |
| vermagic | `5.10.246-android12-9-gcfd3430d0090-dirty SMP preempt mod_unload modversions aarch64` |
| 带 `vivo` 后缀的 | 245 个（另一半 245 个无后缀，说明 OEM 模块与平台模块分两批构建） |

**vermagic 直接证实了实机内核版本是 5.10.246**，同时也说明模块是 `modversions`（KMI 符号版本）方式加载的——这决定了后续任何自编内核都必须保持相同的 symbol CRC，否则模块拒载。

## 2. 命名里的硬线索

| 模块 | 含义 |
|---|---|
| `bt_drv_6895.ko`、`clk-dbg-mt6895.ko`、`mtk-cam-plat-mt6895.ko`、`mali_kbase_mt6895_r38.ko`、`mt6895-mt6368.ko` | **整机平台就是 MT6895**，与 DTB 里的 `model = "MT6895"` 互相印证 |
| `dw9800vpd2314.ko` | `PD2314` 是 iQOO Z8 项目代号，说明这颗充电/背光 IC 有设备专属版本 |
| `dw9781c/dw9800k/dw9800v/dw9800w.ko` | Dialog/Renesas 系列电源/闪光灯驱动 |
| `ak7314/ak7375c/ak7377a/ak7377d.ko` | AKM 相机 AF 马达驱动 |
| `mt6368-accdet.ko` | MT6368 PMIC 的耳机检测 |
| `aw36515fcr.ko` | AWINIC 闪光灯 |

## 3. 按功能分类（数量）

| 功能 | 模块数 | 说明 |
|---|---:|---|
| 显示/GPU | 14（另 6 个 mali） | `mali_kbase_mt6895_r38`、`mali_mgm_mt6895_r38` 等，注意是 **r38**，不是社区 7.3 树里的 r54 |
| USB | 14 | `c2k_usb*` 系列是 vivo 的 USB 复用 |
| 电源/充电 | 12 | 加上 charger_cooling、board_temp |
| 相机 | 12 | `camera_dpe_isp70`、`camera_eeprom`、`camera_af_media` |
| 传感器 | 12 | — |
| 音频 | 6 | `audio_ipi`、`adsp-v2` |
| 蓝牙/WiFi | 6 + 2 | `bt_drv_6895`、`conninfra`/`connfem`/`connscp` |
| 热管理 | 6 | — |
| NFC | 2 | — |

## 4. 反直觉但重要的一条

`touch`、`panel`、`fingerprint` 在 490 个模块里**一个都没有**——它们被编进了内核镜像（`boot.img` 的 `Image` 里），不是模块。

含义：**移植时要替换的驱动，比模块清单能反映的更多**。触摸、显示、指纹这三块的工作量不在模块层面，而在内核镜像内部；反过来，模块清单能直接告诉你 GPU/相机/充电/连接这些子系统是模块化的，换内核时可以按模块重编。

## 5. 复现

```bash
gh run view 50100595304 --log     # 云端解 EROFS + 生成清单
gh run download 50100595304 -n module-inventory -D .
```

`vendor_dlkm.img` 存在本仓库 release `z8-images` 里（46 MB），流水线 `.github/workflows/inspect.yml` 会自动下载解析。
