# Z8 面板驱动：从实机模块提取到可编译的内核代码

## 1. 源码从哪来

vivo 公开的内核源码里没有任何设备驱动（见 [vivo-vs-ack.md](vivo-vs-ack.md)），
但**实机的 `vendor_boot` ramdisk 里躺着全部 vendor 模块**，其中一个文件名直接点名了面板：

```
panel_hx_nt36672c_vdo_pd2314.ko    418,176 字节
```

它是**未剥符号的 ELF**，`symtab` 完整：

| 符号 | 大小 | 含义 |
|---|---:|---|
| `init_setting_fhd_120hz` | **78,189 B** | 120Hz 点亮序列 |
| `lcm_suspend_setting` | 1,206 B | 休眠序列 |
| `cmd_set_fps_90hz` / `cmd_set_fps_60hz` | 804 B ×2 | 切帧率 |
| `display_mode` | 600 B | 时序表（尚未解码） |
| `ext_params` | 302,040 B | MTK 面板参数总表 |

## 2. 数据格式（破解过程）

MTK 的 LCM 序列不是主线的 `drm_display_mode` 那一套，实测格式：

- **步长 201 字节**：三个数组的长度 `78,189 / 1,206 / 804` **全部能被 201 整除**
  （388 / 6 / 4 条），这是最强的判据
- 首字节 = **payload 长度**（388/389 条目满足"长度之后全 0"这条不变量）
- `payload[0]` = **DCS 命令码**，`payload[1..]` = 参数
- 命令长度范围 **2..17 字节**

即：

```c
struct { u8 count; u8 para[200]; }   /* count = 200 里实际用了多少 */
```

## 3. 生成的驱动代码

[patches/0001-panel-novatek-nt36672c.patch](../patches/0001-panel-novatek-nt36672c.patch)（485 行）在主线
`panel-novatek-nt36672e.c` 上增加：

1. `nt36672c_z8_init()` —— **388 条** `mipi_dsi_dcs_write_seq_multi()`，逐字节对应实机模块
2. `nt36672c_z8_suspend()` / `_fps_90()` / `_fps_60()` —— 各 4 条
3. `nt36672c_z8_1080x2400_120hz` 显示模式 + `nt36672c_z8_panel_desc`
4. `novatek,nt36672c` 的 of_match 绑定

开头几条（与模块逐字节一致）：

```c
mipi_dsi_dcs_write_seq_multi(ctx, 0xff, 0x10);   /* 厂商页切换 */
mipi_dsi_dcs_write_seq_multi(ctx, 0xfb, 0x01);
mipi_dsi_dcs_write_seq_multi(ctx, 0xb0, 0x00);
```

## 4. 编译验证

| 项 | 值 |
|---|---|
| run | **`50274596710`（success）** |
| 补丁应用 | ✅ `git apply` 通过 |
| `Image.gz` | 14,975,327 字节（引入 388 条命令前是 14,969,028，**+6,299**） |
| `kernel.release` | `7.3.0-z8-ge952658b78ef-dirty` |
| artifact | `z8-kernel` 32,005,751 字节 |

## 5. 已知限制

1. **时序参数仍是近似值**：`display_mode`（600 B）还没解码，现在的 1080x2400@120 的
   porch/clock 是估的。解码后需要替换。
2. **suspend / 切帧率函数还没接进 `drm_panel_funcs`**：因为 MIPI 的 suspend 与
   `drm_panel` 的 `.disable` 语义不完全对应，需要一次适配。目前只保证点亮。
3. **`ext_params`（302 KB）未解析**：那是 MTK 的多帧率/多模式参数表，动态刷新率要用到。

## 6. 复现

```bash
# 从实机模块提取
python tools/panel_init_extract.py \
  /path/to/panel_hx_nt36672c_vdo_pd2314.ko  z8-panel-init.h

# 云端编译验证
gh workflow run z8-build.yml
```
