# Gemini CLI

- 将 `settings.json` 合并到新机的 `~/.gemini/settings.json`。保留原有登录方式选择、IDE 集成开关和界面主题，去掉 IDE 引导状态。首次使用时在新机完成认证。
- `GEMINI.original.md` 是现有 `~/.gemini/GEMINI.md` 的存档，原用户主目录已写成 `~/`。迁移时以顶层 `AGENTS.md` 为通用正文，将原文件中仍需要的工具约定合并到 `~/.gemini/GEMINI.md`，将 Benchless 段落放回项目内。这个全局路径也会被 Antigravity 读取。
- 自定义子 Agent `agents/flag-ct-analyzer.md` 的原路径为 `~/.gemini/agents/flag-ct-analyzer.md`。它使用对应研究项目的分析输入和脚本。共享技能见 `../../shared/skills/`。

本机 Gemini CLI 的 `settings.json` 没有额外的 `mcpServers`。Benchless MCP 配置属于 Antigravity，见 `../antigravity/`。
