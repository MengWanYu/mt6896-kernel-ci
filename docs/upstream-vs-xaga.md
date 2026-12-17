# 三方对比：上游 Linux 7.3 / xaga 7.3 / vivo 5.10.233

这张表回答一个问题：**xaga 的 7.3 树到底"脏"到什么程度？它是干净的上游 + 一层 vendor，还是把上游改得面目全非？**

## 1. 上游 7.3 vs xaga android18-7.3（文件级）

| 类别 | 数量 |
|---|---:|
| 两边都有 | 96,074 |
| **仅 xaga 有**（vendor/板级新增） | **7,060** |
| 仅上游有（被裁掉） | **6** |

**结论：xaga 树 ≈ 上游 7.3 + 7,060 个新增文件，只删了 6 个上游文件。**

这是个非常好的结构——说明它没有把上游改烂，而是**叠加**了一层 vendor。对移植意味着：上游部分可以放心跟（将来升 7.4/7.5 时冲突面小），要维护的只有那 7,060 个文件。

## 2. vendor 层都在哪（仅 xaga 有的，按目录）

| 目录 | 文件数 | 内容 |
|---|---:|---|
| `drivers/misc` | 3,877 | MTK 厂商栈主体（`mediatek/` 子树） |
| `drivers/gpu` | 980 | Mali kbase（r54）+ mtk GPU |
| `drivers/media` | 542 | camsys / ISP |
| `drivers/tee` | 276 | 安全世界 |
| `sound/soc` | 252 | 音频 codec/平台 |
| `drivers/input` | 233 | 触摸 / 按键 / 传感器 |
| `drivers/power` | 145 | 充电 / 电量计 |
| `arch/arm64` | 106 | **设备树 + 板级代码** |
| `drivers/clk` | 101 | 时钟表 |
| 其余 | ~600 | regulator / pinctrl / thermal / interconnect 等 |

## 3. 三方放在一起看

| 侧 | 内核版本 | vendor 代码量 | 设备专属代码 |
|---|---|---:|---|
| vivo 公开源码 | 5.10.233 | **0 个文件** | **0 个文件**（连 defconfig 和 DTS 都没有） |
| Google ACK | 5.10.245 | — | — |
| xaga 社区树 | 7.3 | 7,060 个文件 | 有（`xaga.dts`、`build.config.xiaomi.xaga` 等） |

**这就是为什么移植必须以 xaga 树为基座**：Z8 自己的 vendor 代码在公开渠道一份都没有，而 xaga 提供了同平台（MT6895！）的完整 vendor 层，且它只覆盖/新增、不破坏上游。

## 4. 对移植的直接含义

1. **平台层**：那 3,877 个 `drivers/misc/mediatek` 文件就是 MTK 厂商栈，vivo 的 490 个模块里 190 个能在这里找到同名源码（见 [porting-map.md](porting-map.md)）。
2. **板级**：`arch/arm64` 下 106 个新增文件是设备树，xaga 的板级 DTS 要整段换成 Z8 的（已完成反编译，见 [device-facts.md](device-facts.md)）。
3. **升级路径**：因为只裁了 6 个上游文件，将来从 7.3 跟到 7.4/7.5 的代价主要是 vendor 层自维护，不是解冲突。

## 5. 复现

```bash
gh run view 50103519609 --log      # 云端跑的三方对比
gh run download 50103519609 -n upstream-diff -D .
```

对应工作流：`.github/workflows/map.yml` 的 `upstream` job。
