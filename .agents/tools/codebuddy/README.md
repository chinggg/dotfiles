# CodeBuddy

`settings.json` 从 CodeBuddy CLI 2.158.0 的 `~/.codebuddy/settings.json` 提取，保留模型、推理档位、主题和插件开关。新机将对应字段合并到 `~/.codebuddy/settings.json`。

`plugin-inventory.json` 记录插件的来源市场、显式选择和能查到的版本。在 CLI 或 IDE 的插件管理中按需重装，市场清单由应用初始化。

旧机的 `~/.codebuddy/skills` 链接到 `~/.workbuddy/skills`；技能统一由 [../../shared/skills.json](../../shared/skills.json) 管理。需要全局协作规则时，在 `~/.codebuddy/CODEBUDDY.md` 引用仓库根目录的 `AGENTS.md`。本机的用户级 `CODEBUDDY.md`、`rules/`、`agents/` 和 MCP 配置在检查时尚未建立，项目级约定继续随各项目维护。受信目录按新机的项目逐个确认。

[CodeBuddy 目录配置](https://www.codebuddy.ai/docs/cli/codebuddy-dir) · [CodeBuddy 记忆与引用](https://www.codebuddy.ai/docs/cli/memory)
