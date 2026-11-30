# Claude Code 和 Claude Desktop

| 本目录 | 新机位置或用途 |
| --- | --- |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` 的原有内容。可在该入口加入对上层全局 `AGENTS.md` 的引用。 |
| `settings.json` | 合并到 `~/.claude/settings.json`。保留署名、模型偏好、外观、插件开关、插件源、状态行和 Herdr Hook。 |
| `statusline-command.sh` | `~/.claude/statusline-command.sh`。依赖 `bash`、`jq` 和 `git`。 |
| `hooks/herdr-agent-state.sh` | `~/.claude/hooks/herdr-agent-state.sh`。只在使用 Herdr 时需要。 |
| `plugin-inventory.json` | 安装过的插件、版本、作用域、开关及插件源。用它在新机恢复所需插件。 |
| `shell-aliases.zsh.example` | 原 `~/.zshrc` 中的 `cld` 别名，作为参考留存。 |
| `desktop/claude_desktop_config.json` | 在 Claude Desktop 中恢复浏览器、Cowork、侧栏和编辑器相关的偏好，或合并到 `~/Library/Application Support/Claude/claude_desktop_config.json`。 |
| `desktop/appearance.json` | Claude Desktop 界面语言、主题和缩放偏好的记录。 |

`~/.claude/skills` 不再整体链接到 `~/.agents/skills`，由 `shared/sync-skills.py` 按清单逐个软链。原有 Claude Code 和 Claude Desktop 文件里都没有用户级 MCP 定义，连接器按新机账户授权。

Claude Code 两个跳过权限确认的设置在旧机为启用状态，归档保留了这一信息，恢复用的 `settings.json` 按新机的提示规则处理。`cld` 别名启动 Claude Code 时会跳过权限提示，放在独立参考文件中，供你按使用环境选择。Claude Desktop 的账号级授权、可信目录和恢复会话状态由新机重新选择。
