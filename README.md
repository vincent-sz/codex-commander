# codex-commander

让 **Antigravity (Gemini)** 作为总指挥，统一调度本机 **ChatGPT 桌面端内置 Codex (GPT)** 进行代码施工、独立出方案、方案核查、代码审查与快速问答的协作技能包。

## 前提条件（macOS）

1. 已安装并登录 **Antigravity**
2. 已安装并登录 **ChatGPT macOS 桌面端**（内置 Codex CLI）
3. （可选，推荐）已安装 `tmux`，用于在右侧终端实时围观原版 Codex 界面（可通过 `brew install tmux` 安装）

## 一键安装

### 方式一：直接让 Antigravity 帮你装（最省事）

打开 Antigravity，把下面这段话直接发给它：

> 请帮我从 `https://github.com/vincent-sz/codex-commander` 下载并运行 `install.sh`，把 `codex-commander` 技能和配套工具安装到本机，并帮我检查环境是否就绪。

### 方式二：在终端里手动安装

```bash
git clone https://github.com/vincent-sz/codex-commander.git /tmp/codex-commander && bash /tmp/codex-commander/install.sh
```

## 日常怎么用

装好后，在 Antigravity 对话里直接说：

- “这块交给 Codex/GPT 来做”
- “这个方案让 GPT 也独立出一份”
- “让 GPT 看看我的方案”
- “让 GPT 审一下刚才的改动”
- “问问 GPT 怎么看”

想在右侧终端实时围观 Codex 干活时，在终端里输入一次 `codex-live` 即可。

## 许可证

本项目采用 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)。
