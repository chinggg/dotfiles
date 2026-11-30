# Agent 配置

在新机把这个目录交给 Agent，并说明要恢复哪些工具。例如：

> 读取 RESTORE.md 和 restore.json，把 Codex 和 Claude 的基础配置及共享技能恢复到这台机器。核对现有配置，报告已恢复的内容和缺少的依赖。

- [RESTORE.md](RESTORE.md) 说明如何探测本机、合并配置、核对结果。
- [restore.json](restore.json) 声明各工具的文件、目标路径、合并字段和可选依赖。基础配置只需目标客户端及其原生用户目录，可以由 Agent 直接恢复。
- [AGENTS.md](AGENTS.md) 是默认的英文画像，[AGENTS-zh.md](AGENTS-zh.md) 是中文版。两版均按当前提示的语言回复。
- 技能由 [shared/skills.json](shared/skills.json) 统一声明：自己写的源码在 `shared/skills/`，网上的只记 URL 和 commit。运行 `python3 shared/sync-skills.py` 按清单软链到各 Agent 目录，见[共享技能](shared/skills/README.md)。

可选集成有各自的条件。插件和扩展按 ID 从原生市场重装。Zotero、Zulip 和 Mattermost 用各自的登录或授权流程。Herdr、cmux、状态栏、Benchless 桥接及部分技能依赖新机安装的软件或项目文件。

详细记录在各工具目录。[Codex](tools/codex/README.md) · [Claude](tools/claude/README.md) · [Gemini CLI](tools/gemini/README.md) · [Antigravity](tools/antigravity/README.md) · [CodeBuddy](tools/codebuddy/README.md) · [WorkBuddy](tools/workbuddy/README.md) · [共享技能](shared/skills/README.md)
