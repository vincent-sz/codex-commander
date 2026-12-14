#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$HOME/.gemini/config/skills/codex-commander"
BIN_DIR="$HOME/.gemini/antigravity/bin"
LOCAL_BIN="$HOME/.local/bin"

echo "==> 正在安装 codex-commander..."

mkdir -p "$SKILL_DIR" "$BIN_DIR" "$LOCAL_BIN"

cp "$SCRIPT_DIR/SKILL.md" "$SKILL_DIR/SKILL.md"
cp "$SCRIPT_DIR/bin/codex-worker" "$BIN_DIR/codex-worker"
cp "$SCRIPT_DIR/bin/codex-review" "$BIN_DIR/codex-review"
cp "$SCRIPT_DIR/bin/codex-live" "$BIN_DIR/codex-live"
cp "$SCRIPT_DIR/bin/codex-live-bridge.py" "$BIN_DIR/codex-live-bridge.py"

chmod +x "$BIN_DIR/codex-worker" "$BIN_DIR/codex-review" "$BIN_DIR/codex-live" "$BIN_DIR/codex-live-bridge.py"

ln -sf "$BIN_DIR/codex-worker" "$LOCAL_BIN/codex-worker"
ln -sf "$BIN_DIR/codex-review" "$LOCAL_BIN/codex-review"
ln -sf "$BIN_DIR/codex-live" "$LOCAL_BIN/codex-live"

# 确保 ~/.local/bin 在 zsh PATH 中
ZSHRC="$HOME/.zshrc"
if [ -f "$ZSHRC" ] && ! grep -q 'HOME/.local/bin' "$ZSHRC"; then
  printf '\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "$ZSHRC"
  echo "已将 ~/.local/bin 加入 ~/.zshrc 的 PATH。"
elif [ ! -f "$ZSHRC" ]; then
  printf 'export PATH="$HOME/.local/bin:$PATH"\n' > "$ZSHRC"
  echo "已创建 ~/.zshrc 并加入 ~/.local/bin 到 PATH。"
fi

echo ""
echo "==> 安装完成！环境自检："

CHATGPT_CODEX="/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
if [ -x "$CHATGPT_CODEX" ]; then
  echo "  [OK] 已检测到 ChatGPT 桌面端内置 Codex CLI"
else
  echo "  [注意] 未检测到 ChatGPT 桌面端内置 Codex CLI：$CHATGPT_CODEX"
  echo "        请先安装并登录最新版 ChatGPT macOS 桌面端。"
fi

if command -v tmux >/dev/null 2>&1; then
  echo "  [OK] 已检测到 tmux（支持右侧实时围观窗口 codex-live）"
else
  echo "  [提示] 未检测到 tmux，无法打开 codex-live 实时围观窗口。"
  if command -v brew >/dev/null 2>&1; then
    echo "        可执行安装：brew install tmux"
  else
    echo "        请先安装 Homebrew 后执行：brew install tmux"
  fi
fi

echo ""
echo "全部文件已就位。新开一个 Antigravity 对话即可开始使用。"
