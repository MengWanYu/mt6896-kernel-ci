# 共用片段：被其它脚本 source。不要直接执行。
# 约定：
#   - 脚本可以在任意工作目录被调用，但 expdb/ 与 z8-dump/ 必须相对于当前目录存在
#   - 仓库内的 python 工具在 $TOOLS（本目录）；expdb_pull.py 依赖 LK-project，留在工作区，用 EXPdb_PULL 覆盖
set -u
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="MengWanYu/mt6896-kernel-ci"
PULL="${EXPdb_PULL:-$TOOLS/expdb_pull.py}"

need() { command -v "$1" >/dev/null 2>&1 || { echo "!! 缺少命令 $1"; exit 9; }; }

# 多设备时防止误操作：只要设了 Z8_SN，就让本脚本里所有 fastboot/adb 只认这一台。
# 起因：2026-12-28 现场同时挂着 10AE4Y0MDE000BL（本项目）与 10AE742ZRF000HY（另一台），
# 裸 `fastboot erase/boot` 会报 "more than one device" 或更糟——打到错的机器上。
# 反过来，没设 Z8_SN 时行为完全不变（保持向后兼容）。
if [ -n "${Z8_SN:-}" ]; then
  export ANDROID_SERIAL="$Z8_SN"
  echo "== 目标设备锁定：ANDROID_SERIAL=$ANDROID_SERIAL =="
fi

# run id -> release tag（每次构建一个不可变 tag）
tag_for_run() { echo "z8-boot-$1"; }

# 从 Release 的 HEAD.txt 取 run id（latest 指针）
latest_run() {
  local d; d=$(mktemp -d)
  gh release download z8-boot --repo "$REPO" --pattern HEAD.txt -D "$d" --clobber 2>/dev/null || true
  local r=""; [ -f "$d/HEAD.txt" ] && r=$(sed -n 's/^run=//p' "$d/HEAD.txt" | head -1)
  rm -rf "$d"; echo "$r"
}

# 解析 run -> tag，校验 HEAD.txt 里的 commit 前缀
resolve_tag() {
  local run=$1 expect=${2:-}
  local tag; tag=$(tag_for_run "$run")
  local d; d=$(mktemp -d)
  gh release download "$tag" --repo "$REPO" --pattern HEAD.txt -D "$d" --clobber 2>/dev/null || true
  if [ ! -f "$d/HEAD.txt" ]; then echo "!! Release $tag 没有 HEAD.txt（构建可能还没发布）" >&2; rm -rf "$d"; return 1; fi
  if [ -n "$expect" ] && ! grep -qi "$expect" "$d/HEAD.txt"; then
    echo "!! $tag 的 commit 不是 $expect：" >&2; cat "$d/HEAD.txt" >&2; rm -rf "$d"; return 2; fi
  rm -rf "$d"; echo "$tag"
}
