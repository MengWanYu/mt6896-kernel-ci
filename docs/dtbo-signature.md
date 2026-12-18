# dtbo 的 vivo 签名：为什么不能随便改

## 1. 布局实测

`dtbo.img` 共 233,472 字节，结构是：

```
0x0000  头 32 字节（大端）：magic 0xd7b7ab1e, total=229031, hsize=32,
        entries_offset=32, count=1, page_size=32, version=2048
0x0020  entry 32 字节：size=228967, offset=64, id=0, rev=0
0x0040  payload 228,967 字节（FDT，\xd0\x0d\xfe\xed）
0x37e27 **vivo 签名块 4,441 字节**   ← 关键
0x39000 文件尾（刚好 57×4096 = 233,472）
```

签名块里的字符串：

```
cert1          SHENZHEN1        vivo-mobile0
150604031444Z  350604031444Z    （证书有效期 2015-06-04 → 2035-06-04）
```

**这不是 Android 的 AVB**（镜像里搜不到 `AVBf`），是 vivo 自己的一套 dtbo 签名。

## 2. 含义

| 事实 | 后果 |
|---|---|
| 签名覆盖 payload（228,967 字节） | 改一个字节签名就失效 |
| 没有 vivo 私钥 | **无法重新签名** |
| bootloader 若校验该签名 | 改过的 dtbo 会被拒绝 → 无法启动 |

所以结论分两种：

- **bootloader 校验**：`dtbo` 必须保持原样，一个字节都不能动
- **bootloader 不校验**（解锁 + 关闭验证的情况下常见）：改动的 dtbo 可以用

**这一条必须上机验证**，离线无法判定。

## 3. 我们能做的：原地替换工具

`tools/dtbo_payload_swap.py`：

- 复用原头部与 entry 表，只替换 payload
- 原样保留签名块（虽然它已与新 payload 不符）
- 保持 `total_size` 与 `entry.size` 一致

**验证**：用原始 DTB 回填 → 输出与原 `dtbo.img` **sha256 完全一致**
（`d2f248b6…`），说明工具的重建逻辑与 vivo 的布局严丝合缝。

## 4. 因此，改设备树的正确顺序应该是

1. **先尝试不改 dtbo**：把需要的改动放进 `vendor_boot` 的 DTB（那份只受 AVB 保护，可以用
   `--disable-verification` 绕过），dtbo 保持原样
2. 若必须改 dtbo：用本工具换 payload，接受"签名失效"，并准备好如果 bootloader 拒绝就刷回原镜像
3. 永远先备份 `dtbo.img`（分区包里那份就是）

## 5. 一个副作用

因为签名块在 payload 之后、且不带长度字段，**payload 变长时签名块会整体后移**。
如果 bootloader 按"文件末尾倒数 N 字节"定位签名，后移就会导致它读错位置。
所以本工具在 payload 尺寸变化时会改变文件长度——这是需要真机验证的第二件事。
