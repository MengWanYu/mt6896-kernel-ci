# mt6896-kernel-ci

iQOO Z8（vivo，MT6896 / 天玑 8200）内核移植的云端编译与比对工作区。

本仓库只存放 **CI 流水线与脚本**，内核源码在流水线运行时获取，不落仓库。

## 目前查清的事实

| 项 | 结论 |
|---|---|
| vivo 发布的内核源码 | `android_15.0_kernel_MT6896.tar.gz`，**5.10.233** |
| 该源码内容 | 纯 Android Common Kernel（ACK）树，**不含任何设备代码**：无 MT6896 defconfig、无 xaga/mt6896 设备树、无 vendor 驱动 |
| 实机内核 | `5.10.246-android12-9-gcfd3430d0090-dirty`，2026-10 安全补丁级 |
| Google ACK 公开最新 | `android12-5.10` 分支 tip = 5.10.245，最新 tag `android12-5.10.245_r00`（无 246） |
| 差值 | 公开源码比实机落后 **13 个 stable 版本**（233 → 246），设备相关代码全部在 vivo 私有树里 |

结论：vivo 履行 GPL 的方式是只放 ACK 原树。要做设备内核，vendor 部分必须另找来源
（同平台的 MT6895 / xaga 社区树 `xaga-android18-7-3-devs/android_kernel_xiaomi_mt6895-android18-7.3` 是最接近的参照）。

## 流水线

`.github/workflows/build.yml`，`workflow_dispatch` 手动触发：

- `target=ack`：稀疏克隆 Google ACK 指定 tag，用 AOSP clang-r416183b 编 `gki_defconfig`
- `target=vivo`：从本仓库 release `vivo-source` 下载 vivo 原始 tarball，解包后编译

两者产物都是 `Image.gz` / `Image` / `System.map` / `.config`，作为 artifact 保留 30 天。

跑之前先腾磁盘：runner 只有 14 GB，工作流里已删除 dotnet/ghc/android-sdk 等预装目录。

## 为什么不在本地编

本机 Ryzen 5 5600 / 16 GB，可用内存常年只有 5 GB 出头，`-j12` 编 arm64 内核必 OOM；
且原生 Windows 没有 make/clang，Git Bash 也不支持符号链接（这套源码里有 7 个符号链接）。
