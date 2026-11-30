# Antigravity

| 目录中的文件 | 新机位置或用途 |
| --- | --- |
| `config/config.json` | 将界面设置合并到 `~/.gemini/config/config.json`。在新机按需设置远程控制和执行权限。 |
| `config/hooks.json` 和 `config/hooks/herdr-agent-state.sh` | 合并到 `~/.gemini/config/`。原有 cmux、Herdr Hook 中的旧主目录已改为 `$HOME`。Herdr 脚本标记为由其安装器维护，也可以通过安装 Herdr 集成重建。 |
| `config/mcp_config.example.json` | Benchless MCP 模板。将 `<ABSOLUTE_BENCHLESS_CHECKOUT>` 替换为新机的绝对目录，确认桥接脚本存在且能找到 `uv` 和 Codex，再将 `mcpServers` 条目合并到 `~/.gemini/config/mcp_config.json`。旧机的 `bridge.py` 当时未纳入项目 Git，恢复前需单独确认文件能取回。 |
| `cli/settings.json` 和 `cli/statusline.sh` | 合并或部署到 `~/.gemini/antigravity-cli/`。模型名来自旧设置，状态栏脚本用到 `jq`、`git`、`sed`。 |
| `app/settings.json` | 原路径 `~/Library/Application Support/Antigravity/User/settings.json`。 |
| `ide/settings.json` | 原路径 `~/Library/Application Support/Antigravity IDE/User/settings.json`。 |
| `app/extensions.json` 和 `ide/extensions.json` | 两个应用各自的扩展标识和版本清单。按需从扩展市场安装，版本作为参考。 |

- 全局画像使用 `~/.gemini/GEMINI.md`，原配置快照在 `../gemini/GEMINI.original.md`。原 `~/.gemini/config/skills` 是指向 `~/.agents/skills` 的链接；如需启用，在 `../../shared/skills.json` 的 `targets` 里加上该目录。
- 当前 Antigravity 插件和 Sidecar 配置目录为空。扩展缓存和旧版技能目录内的失效链接不在包中。MCP 的实际定义在共享配置中，旧 App 路径曾通过符号链接指向它。
- 已从可恢复设置移除旧机的 `trustedWorkspaces`、全局授权、宽松执行模式、权限预设、浏览器 JS 策略、远程主机名和迁移状态。旧项目记录包含本机路径和权限授予，按新机真实项目重新建立。两个 `argv.json` 只包含默认崩溃报告设置和各自的实例 ID。
