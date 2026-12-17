# 云端构建矩阵（全部在 GitHub Actions 完成）

本仓库四条流水线，全部验证过：

| 流水线 | 作用 | 最近一次 run | 结果 |
|---|---|---|---|
| `build.yml` (`target=ack`) | 编 Google ACK 指定 tag | `50093371735` | ✅ |
| `build.yml` (`target=xaga`) | 编 xaga 社区 7.3 树 | `50113699311` | ✅ |
| `dtc.yml` | DTS → DTB 往返验证 | `50093065576` | ✅ |
| `inspect.yml` | 云端解 EROFS 取 vendor_dlkm 模块 | `50100829775` | ✅ |
| `map.yml` | 模块→源码映射 + 上游 7.3 对比 | `50103519609` | ✅ |

## 内核构建产物

| 目标 | kernel.release | `Image` | `Image.gz` | artifact |
|---|---|---:|---:|---:|
| ACK 5.10.233（= vivo 发布版） | `5.10.233-gedc37534bf40` | 30,165,504 | 14,749,251 | 31,242,465 |
| ACK 5.10.245（公开最高） | `5.10.245-gfc155c75e608` | 30,233,088 | 14,789,957 | 31,330,562 |
| **xaga android18-7.3** | **`7.3.0-4k`** | **36,256,256** | **14,952,307** | **31,896,368** |

## 7.3 构建踩过的三个坑（都已写进 workflow）

1. **clang 版本**：5.x 用 AOSP `clang-r416183b`（12.0.5）；7.x 要求 `>= 17.0.1`，改用 Ubuntu 24.04 的 `clang-18`。
2. **`dwarf.h`**：7.x 的 `scripts/gendwarfksyms` 需要 `libdw-dev`（连同 `dwarves`）。
3. **BTF**：runner 的 pahole 无法生成 BTF，报 `Reached the limit of per-CPU variables: 4096` / `Failed to generate BTF for vmlinux`；构建前用 `scripts/config -d DEBUG_INFO_BTF -d DEBUG_INFO_BTF_MODULES` 关闭即可。

复现任意一行：

```bash
gh workflow run build.yml -f target=xaga -f ref=android18-7.3 -f defconfig=gki_defconfig
gh workflow run build.yml -f target=ack  -f ref=android12-5.10.233_r00 -f defconfig=gki_defconfig
```

## 结论

xaga 的 7.3 树**能在标准 GitHub runner 上从零编出 `Image.gz`**，不需要 Android 的构建系统脚手架（`build/build.sh`）、不需要 `repo`、不需要 vendor prebuilt 仓库。
说明这套树的自包含性很好，可以直接作为 Z8 移植的基座。
