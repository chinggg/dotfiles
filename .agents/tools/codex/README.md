# Codex

| 本目录 | 新机位置或用途 |
| --- | --- |
| `config.toml` | 合并到 `~/.codex/config.toml`。保留新机生成的插件源和桌面集成配置。这里保留模型、推理、上下文、TUI、桌面外观、插件开关与用户配置的 MCP。 |
| `keybindings.json` | `~/.codex/keybindings.json`。 |
| `agents/agy-worker.toml` | `~/.codex/agents/agy-worker.toml`。依赖新机可运行的 Antigravity CLI `agy`。 |
| `hooks.json` 和 `herdr-agent-state.sh` | 分别合并到 `~/.codex/hooks.json` 和放到 `~/.codex/herdr-agent-state.sh`。只在使用 Herdr 时需要。 |
| `plugin-inventory.json` | 插件 ID、原有开关及本机缓存观察到的版本。缓存记录本身无法证实某个插件已启用。 |
| `terminal-integrations.json` | Herdr 和 cmux 的原有事件清单。cmux 的脚本由安装程序生成，在新机重新启用集成。 |
| `automations/update-mydealz-gzg/automation.toml.example` | 原有暂停中的自动化定义，用于在新机重新创建。指定新项目并核对发布步骤后再启用。 |

全局说明使用上层的 `AGENTS.md`，生效位置为 `~/.codex/AGENTS.md`。技能由 `shared/sync-skills.py` 软链到 `~/.agents/skills/`。

`openaiDeveloperDocs` 保留原地址。`zotero` 保留本地模式，需要新机安装 `zotero-mcp` 并重新授权。桌面版找不到命令时，将 `command` 改成新机上的实际绝对路径。`computer-use`、`node_repl` 和桌面通知命令由应用安装重新生成。

新机单独确认工作区信任、命令批准、Hook 信任和帐号连接器。旧机上的项目目录表、信任哈希、批准规则、辅助进程信任设置、账号级连接器选择及宠物 ID 属于原机状态。内置市场的缓存路径由客户端生成。

旧配置里的 `features.js_repl = false` 对应的功能开关已退役，恢复时省略。
