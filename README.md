# mt6896-kernel-ci

iQOO Z8（vivo，天玑 8200）内核移植的云端编译与比对工作区。

本仓库只放 **CI 流水线与文档**，内核源码在流水线运行时获取。

## 已查清的事实

### 1. vivo 发布的源码到底是什么

| 项 | 结论 |
|---|---|
| 文件名 | `android_15.0_kernel_MT6896.tar.gz`（192 MB，2026-12-17 下载） |
| 版本 | **5.10.233**（`Makefile`: VERSION=5 PATCHLEVEL=10 SUBLEVEL=233） |
| 内容 | 纯 Google ACK 树：无 MT6896 defconfig、无设备 DTS、无 MTK vendor 驱动 |
| 与干净 ACK 5.10.233 逐文件比对 | 相同 70,933；改动 **61**；仅 vivo 有 4,214（绝大多数是 `scripts/dtc/include-prefixes/` 符号链接在 Windows 解包时被实体化的假象）；仅 ACK 有 22 |
| 实机内核 | `5.10.246-android12-9-…-dirty`（2026-10 安全补丁级） |
| Google 公开 ACK 最高 | **5.10.245**（`android12-5.10` 分支 tip 与最新 tag 均为 245，**没有 246**） |

详细比对见 [docs/vivo-vs-ack.md](docs/vivo-vs-ack.md)。

### 2. 云端编译（已验证）

用 AOSP `clang-r416183b` + 原生 `make`，在 `ubuntu-24.04` runner 上编 `gki_defconfig`：

| 项 | 值 |
|---|---|
| 输入 | ACK tag `android12-5.10.245_r00` |
| 产物 | `Image` 30,233,088 字节；`Image.gz` 14,789,957 字节 |
| `kernel.release` | `5.10.245-gfc155c75e608` |
| artifact | `kernel-ack-gki_defconfig`，31 MB，保留 30 天 |
| 耗时 | 约 12 分钟（含工具链拉取） |

触发方式：

```bash
gh workflow run build.yml -f target=ack -f ref=android12-5.10.245_r00 -f defconfig=gki_defconfig
```

`target=vivo` 会改用本仓库 release `vivo-source` 里的 vivo 原始 tarball（尚未上传，因公开最高只到 245 且 vivo 树≈ACK 233）。

### 3. 实机分区（已解析）

详见 [docs/device-facts.md](docs/device-facts.md)。要点：

- `vendor_boot` 内嵌 DTB 的根节点是 **`model = "MT6895"`**，与 xaga（Redmi Note 11T Pro）同一平台基座
- `dtbo.img` 是单个设备 overlay（228,967 字节），已反编译出 465 KB DTS，含 novatek 触摸、aw8697 触觉、richtek 充电、goodix 指纹等
- `vendor_dlkm.img` 是 **EROFS**（magic `0xe0f5e1e2`），本机无 erofs 工具，需要在云端解析

### 4. 不能从这里得到的东西

- **设备 dtb/dtbo 无法由 vivo 的源码编译生成**——源码里没有 `arch/arm64/boot/dts/` 下的 MT6896 设备树，设备树只存在于实机 `dtbo` 分区（已提取反编译）。
- 因此本流水线产出的是 **GKI 内核镜像**，不是可直接刷入 Z8 的完整 boot 镜像。

## 为什么不在本地编

本机 Ryzen 5 5600 / 16 GB（空闲常仅 5 GB），`-j12` 编 arm64 内核会 OOM；原生 Windows 无
make/clang，Git Bash 也不支持符号链接（这棵树里有约 4,200 个符号链接）。
