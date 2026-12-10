#!/usr/bin/env bash
set -euo pipefail

SRC_DIR="$(cd "$(dirname "$0")" && pwd)"
DST_DIR="$HOME/.gemini/config/plugins/mm-ad-compliance"

echo "============================================================"
echo "  MiraiMind 买量素材风控自检插件 (mm-ad-compliance v3.0 精准渠道版)"
echo "  正在安装全局监控插件，并联动升级本机 xmp-upload..."
echo "============================================================"

mkdir -p "$HOME/.gemini/config/plugins"
rm -rf "$DST_DIR"
mkdir -p "$DST_DIR"

cp "$SRC_DIR/plugin.json" "$DST_DIR/"
cp "$SRC_DIR/README.md" "$DST_DIR/"
cp "$SRC_DIR/patch_xmp_upload.py" "$DST_DIR/"
cp -R "$SRC_DIR/rules" "$DST_DIR/"
cp -R "$SRC_DIR/skills" "$DST_DIR/"

echo "[3/3] 正在检测并联动升级本机 xmp-upload..."
if command -v python3 >/dev/null 2>&1; then
    PYTHONIOENCODING=utf-8 python3 "$DST_DIR/patch_xmp_upload.py"
elif command -v python >/dev/null 2>&1; then
    PYTHONIOENCODING=utf-8 python "$DST_DIR/patch_xmp_upload.py"
else
    echo "  [提示] 未检测到 python3，跳过 xmp-upload 脚本注入（全局规则仍正常生效）。"
fi

echo ""
echo "✅ 安装成功！目标路径: $DST_DIR"
echo "无需重启 Antigravity，从下一轮对话起自动生效（支持 TC / JP / KR / EN）。"
