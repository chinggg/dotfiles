# WorkBuddy

安装来源为 WorkBuddy 5.11.3 的 `~/.workbuddy/`。新机先登录，再将以下文件中的相关字段合并到客户端生成的配置。

| 文件 | 对应位置和用途 |
| --- | --- |
| `settings.json` | `~/.workbuddy/settings.json`。插件显式开关、模型优化和技能调用方式。 |
| `app/app-config.json` | `~/.workbuddy/app/app-config.json`。语言、记忆和 Agent Teams 开关。 |
| `mcp.json` | `~/.workbuddy/mcp.json`。五个用户级 MCP 定义。 |
| `.codebuddy/settings.local.json` | `~/.workbuddy/.codebuddy/settings.local.json`。保留 `computer-use` 禁用状态。 |
| `USER.md` | 新机 `~/.workbuddy/user-<账号ID>-personal/USER.md`。保留旧文件中的通用背景和沟通偏好，完整协作规则见仓库根目录 `AGENTS.md`。 |
| `plugin-inventory.json` | 供选择重装范围。市场技能 BrowserSkill 通过 SkillHub 重装。自定义技能（会议审稿）由 `../../shared/skills.json` 软链到 `~/.workbuddy/skills/`。 |

## MCP 依赖

- `zulip` 使用 `uvx` 和原有固定包版本。为 `WORKBUDDY_ZULIP_CONFIG` 填写新机上获准使用的配置文件路径。保留只读工具和临时状态设置。
- `mattermost` 使用 `uvx`。`WORKBUDDY_MATTERMOST_URL` 填目标服务地址，在新机按账号重新授权。保留原来的 cookie 模式，以及关闭写入、自动登录和环境信任的设定。
- `computer-use`、`mobile-mcp`、`zotero` 保留禁用。若以后启用 `computer-use`，用 `WORKBUDDY_COMPUTER_USE_CLI` 指向已安装的 MCP 客户端脚本，并按需指定 `WORKBUDDY_NODE_BIN` 和 `WORKBUDDY_CODEX_BIN`。`zotero` 通过 `WORKBUDDY_ZOTERO_MCP_BIN` 指定启动程序。
- 对于 macOS 桌面启动方式，可在本机配置填入安装路径和服务地址，也可让应用进程继承所需变量。`WORKBUDDY_UVX_BIN` 用于配置桌面进程在 `PATH` 上找不到的 `uvx`。

工作区写入许可、设备信任、账号渠道设置、客户端生成的主题资源和市场缓存由新机重新生成或设置。`SOUL.md`、`IDENTITY.md` 和 `BOOTSTRAP.md` 匹配安装包模板，账号的 `MEMORY.md` 则是本地累积记录。按需把审稿技能的 `REVIEW_DIR` 指向当前获准访问的材料目录。

旧机还有一个每天 00:05 执行的签到任务。其原定义依赖账号凭据和旧机脚本，这里记录调度作为参考，新机可按需在应用设置签到提醒。

[WorkBuddy 设置](https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Setting) · [连接器](https://open.workbuddy.cn/docs/connector)
