# vr.ko：KSU 冲突的根源与离线移除方案

## 1. 它是什么（依据 SakiSU 文档）

来源：[XingChenRS/SakiSU](https://github.com/XingChenRS/SakiSU) 的
[docs/vivo.md](https://github.com/XingChenRS/SakiSU/blob/main/docs/vivo.md) 与
`VR-FILTER-UPSTREAM-PR.md`。

> **vivo 的 vendor init 会预加载 `vr.ko`，它与 KernelSU 冲突**——导致 KSU 起不来、
> 甚至无限重启。

SakiSU 给两条独立路径：

| 路径 | 做法 | 特点 |
|---|---|---|
| **运行时过滤** | 在内核里挂钩 `init_module(2)` / `finit_module(2)`，读 ELF `.modinfo` 里的模块名，名字恰好是 `vr` 就返回成功但不加载 | 需要改内核（KSU 侧补丁），不改分区 |
| **冷移除（rmvr）** | 直接改 `vendor_boot` 分区：从 ramdisk 里删掉 `vr.ko` / `vklp.ko`，并清理模块索引里的引用 | 不需要内核补丁，改完刷分区即可 |

SakiSU 自己也说：**"Cold removal is still useful when a preloaded module interferes
before the runtime path is available."**

我们的场景（自编 7.3 内核 + 自制 vendor_boot）→ 走 **冷移除**，因为反正要重打包 vendor_boot。

## 2. 我们在 Z8 上验证到的事实

| 项 | 结果 |
|---|---|
| `vr.ko` 存在 | ✅ `lib/modules/5.10-gki/vr.ko`（192,624 B）与 `lib/modules/vr.ko`（192,632 B）两份 |
| `vklp.ko` | ❌ 本机没有 |
| 模块描述 | `description=vr support module.` |
| 作者 | `author=vivo SW Stability Team` |
| 依赖关系 | `modules.softdep` 里：`softdep vr pre: ufs-mediatek-mod ufs-mediatek mtk-mmc` |
| 加载顺序 | `modules.load` 里排在 `vivo_bsp_engine.ko` 之后、`blk-enhance.ko` 之前 |
| recovery 也会加载 | `modules.load.recovery` 里同样有 `vr.ko` |

我先前从符号表看它像"看门狗"（`register_kprobe`、`blkdev_issue_flush`、`fatal_*` 字段），
这与 SakiSU 的描述并不矛盾：**它是 vivo 的稳定性/校验模块，KSU 的加载行为会触发它**，
结果就是 KSU 起不来。

## 3. 我们做了什么：离线 rmvr

工具：[`tools/vr_rmvr.py`](../tools/vr_rmvr.py)

```
vendor_boot.img
  → 解析 v4 头（page=4096, ramdisk=88,722,049, dtb=331,084）
  → 解 LZ4 legacy ramdisk（27 块）→ cpio 225,927,424 字节
  → 删掉 vr.ko ×2；改写 6 个索引文件
  → 重打包 cpio → LZ4 legacy（高压缩 88,904,960 字节）
  → 回填头部 vendor_ramdisk_size → 输出 vendor_boot_novr.img
```

改写的索引文件：

| 文件 | 变化 |
|---|---|
| `lib/modules/5.10-gki/modules.load` | 3,546 → 3,540 字节 |
| `lib/modules/5.10-gki/modules.load.recovery` | 4,227 → 4,221 字节 |
| `lib/modules/5.10-gki/modules.dep` | 57,430 → 57,401 字节 |
| `lib/modules/modules.load` / `.recovery` / `modules.dep` | 同上（第二份路径） |

注：`modules.softdep` 里的 `softdep vr pre: …` 也一并删掉了（同一行含 `vr`）。

## 4. 产物与校验

| 项 | 值 |
|---|---|
| 输出 | `vendor_boot_novr.img` |
| 大小 | **89,243,648 字节**（原 134,217,728） |
| 条目数 | 1,459 → **1,457**（少 2 个 vr.ko） |
| DTB | 331,084 字节，与原镜像**逐字节一致** |
| `modules.load` | 已无 `vr.ko` |
| 全量名字扫描 | 无 `vr.ko`、无 `vklp.ko` |

## 5. 刷机注意事项

1. **AVB 签名必然失效**：原镜像 dtb 之后有 vbmeta（1600 字节，位于 89,063,424）。
   我们改动了 ramdisk，重算签名需要 vivo 私钥——不可能。所以：
   ```bash
   fastboot --disable-verity --disable-verification flash vendor_boot vendor_boot_novr.img
   ```
   或者先 `fastboot flash vbmeta` 一个 flags=2 的空 vbmeta。
2. **镜像比原分区小**（89 MB vs 128 MB）：`fastboot` 会按镜像大小写入，剩余部分保持原样。
   为保险起见，刷之前先 `fastboot erase vendor_boot` 或刷回 stock 再刷本镜像。
3. **务必先备份**：`fastboot flash` 之前 `fastboot getvar current-slot`，把对应 slot 的 stock
   `vendor_boot` 存好。
4. **保留原始镜像**：`vendor_boot.img` 是回滚的唯一依靠。

## 6. 还需要真机验证的部分

- [ ] 刷入后 KSU 是否能正常加载（`ksud` 是否起来）
- [ ] 是否还有其它预加载模块与 KSU 冲突（可对比 SakiSU 的 `vklp.ko` 名单）
- [ ] 无限重启是否消失——如果还重启，看 ramoops 里的真实原因（可能是 verity 而非 vr.ko）
- [ ] `vr.ko` 移除后是否影响稳定性（它带 `blkdev_issue_flush`、`monitor_hang` 相关逻辑，
      可能与 `monitor_hang.ko`、`aee_hangdet.ko` 有配合）

## 7. 附：SakiSU 的两条路径对照（供参考）

```
路径 A（运行时）：KSU 内核补丁 → hook init_module/finit_module → 名字=="vr" 则不加载
路径 B（冷移除）：改 vendor_boot ramdisk → 删 vr.ko/vklp.ko + 清索引 → 刷分区
我们选 B，因为自编内核要换 vendor_boot，顺路就做了。
```
