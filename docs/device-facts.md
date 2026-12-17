# iQOO Z8 设备事实（从实机分区镜像提取）

数据来源：`iQOOZ8_15.2.19.1最新版分区提取.zip`（20 个分区，共 382 MB，不含 vendor/system 等大分区）。
解包与解析脚本见本目录 `parse_headers.py`、`extract.py`、`scan_fdt.py`。

## 1. 分区清单

| 分区 | 大小 | 说明 |
|---|---|---|
| `boot.img` | 100,663,296 | Android boot image，header **v4**，kernel 20,818,732 字节（gzip），ramdisk 1,409,614 |
| `vendor_boot.img` | 134,217,728 | header **v4**，page 4096，vendor_ramdisk 88,722,049 字节（**LZ4**，magic `02 21 4c 18`），内嵌 DTB 331,020 字节 |
| `dtbo.img` | 233,472 | DTBO 表（**大端**头），32 个 entry，首个 overlay 228,967 字节 |
| `vendor_dlkm.img` | 46,452,736 | vendor 内核模块（ext4） |
| `odm_dlkm.img` | 348,160 | odm 内核模块 |
| `md1img` / `tee` / `scp` / `ssp m` / `mcupm` / `gpueb` / `apusys` / `ccu` / `dpm` / `vcp` / `spmfw` / `audio_dsp` / `pi_img` / `mvpu_algo` / `mcf_ota` | — | MTK 各协处理器固件 |

## 2. 启动参数（vendor_boot cmdline）

```
bootopt=64S3,32N2,64N2 cgroup.memory=nokmem
product.version=PD2314_A_15.2.19.1.W10
fingerprint.abbr=12/SP1A.210812.003
region_ver=W10 product.solution=MTK buildvariant=user
```

`PD2314` 是 iQOO Z8 的项目代号，确认分区包与机型匹配。

## 3. 关键发现：DTB 自称 MT6895

`vendor_boot` 内嵌 DTB 的根节点：

```dts
/ {
    model = "MT6895";
    compatible = "mediatek,MT6895";
    #address-cells = <0x2>;
    #size-cells = <0x2>;
```

这不是 MT6896——**iQOO Z8 的内核设备树与 MT6895 平台共用同一个基座**。
（天玑 8200 在市场口径上叫 MT6896，但内核侧这棵 DTB 落在 MT6895 平台上。）

**含义**：xaga（Redmi Note 11T Pro，MT6895）的 `android18-7.3` 社区树，与 Z8 的
平台基座是同一套。移植时「平台层」可直接对齐，真正要重写的只有板级 overlay。

## 4. 设备专属外设（来自 dtbo overlay）

dtbo 由 `fragment@0 … fragment@29` + `fragment@touch` 组成，即 MTK 典型的
「基座 DTB + 板级 overlay」结构。overlay 里出现的关键 compatible：

| 功能 | compatible | 备注 |
|---|---|---|
| 触摸 | `novatek,NVT-ts-spi-v2` | 外面套 vivo 自己的 `vivo,ts-spi` 与 `vivo,touch-panel-module` |
| 触觉 | `awinic,aw86927_haptic` | 另有 vivo 私有 `vivo,lra_scenes_aw8697` |
| 充电/电源 | `richtek,rt5512`、`mediatek,sn100`、`bq2xxx`、`sc85xx` | 多颗 IC 并存，需按 i2c 地址逐个核对 |
| 显示 | 12 处 panel 相关节点 | L16 / VRF18 一类供电轨道，与 xaga 树里 `drm/panel` 的改法可对照 |
| 指纹 | 20 处（goodix） | 基座 DTB 里也有 goodix 节点 |
| NFC | 30 处 | — |
| 传感器 | 31 处 | — |

## 5. 这些事实怎么用

1. **板级 DTS 有真身了**：`extracted/dtbo-00.dts`（465 KB）就是 Z8 的真实硬件描述，
   移植时以它为事实来源，不要照抄 xaga 的 `xaga.dts`。
2. **平台层可以抄**：既然基座是 MT6895，xaga 树的 `drivers/misc/mediatek`、
   `drivers/gpu/mediatek`、`arch/arm64/boot/dts/vendor/mediatek` 的平台部分可直接对齐。
3. **vivo 私有驱动要自己写或找上游**：`vivo,ts-spi`、`vivo,lra_scenes_aw8697`、
   `vivo,mobile_event` 这些 compatible 在公开源码里不存在，只能按 DT 里的寄存器/中断/
   供电描述重新实现，或改用上游驱动（novatek 触摸、aw8697 haptic 上游都有雏形）。
4. **模块清单还没挖**：`vendor_dlkm.img`（46 MB）里是 vivo 编译的 `.ko`，
   它们的 `vermagic` 能确认内核版本，文件名能给出完整驱动清单——下一步做。

## 6. DTS 往返验证通过（可复现）

反编译出的 DTS 放进了仓库 `dts/z8/`，用云端 `dtc` 重新编译，结果与实机原始 DTB **逐字节相同**：

| 文件 | 重新编译 | 实机原始 | sha256 |
|---|---|---|---|
| `dts/z8/mt6895-base.dts` | 331,020 字节 | 331,020 字节 | `9f1b0085…1904c`（两者一致） |
| `dts/z8/z8-overlay.dts` | 228,967 字节 | 228,967 字节 | `a4061a28…2e041`（两者一致） |

流水线：`.github/workflows/dtc.yml`，`gh run 50093065576` 为证。

**意义**：设备树现在有了可编辑的源码形态，改完能编译回与实机等价的 dtb/dtbo——
这是 7.3 移植里「板级适配」那一步的前提条件。

## 7. dtbo.img 头部布局（厂商私有变体，注意）

实测 Z8 的 `dtbo.img` 头部（233,472 字节，大端）：

```
d7 b7 ab 1e | 00 03 7e a7 | 00 00 00 20 | 00 00 00 20 | 00 00 00 01 | 00 00 00 20 | 00 00 08 00
magic        229,031       32            32            1             32            2048
```

- 第 1 个 DTB payload 从 **offset 64** 开始（= 32 字节头 + 32 字节 entry），长度 228,967，
  正好 `64 + 228,967 = 229,031`（= total_size 字段）。
- 文件尾补齐到 233,472（4 KiB 对齐）。

这与 AOSP `mkdtimg` 的字段语义不一致（AOSP 里第 4/5 字段是 `dt_entry_count` / `dt_entries_offset`，
这里看起来是反的，且 `page_size` 字段值是 32 而不是 4096）。

**结论**：Z8 的 dtbo 由 MTK/vivo 私有工具生成，**不要用 AOSP mkdtimg 直接重打包**。
要产出可刷 dtbo，最稳妥的做法是 **在原镜像上原地替换 payload**（保持头部字节不变），
而不是自己造头部。当前仓库只做到「DTS ↔ DTB 逐字节一致」，重打包未验证。
