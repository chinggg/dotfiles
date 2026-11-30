# 技能

[`../skills.json`](../skills.json) 是唯一的清单。这个目录只放自己写的技能；网上的技能在清单里只记仓库 URL、子路径和固定 commit。

```sh
python3 ~/.agents/shared/sync-skills.py --dry-run   # 先看计划
python3 ~/.agents/shared/sync-skills.py
```

脚本做三件事：

1. 远程技能按 `rev` 稀疏拉取到 `~/.cache/agent-skills/<name>@<rev>`，并把 frontmatter 的 `name` 改成清单里的名字。
2. `"manual": true` 的技能只能按名字调用，不会被模型自动加载：Claude Code 写 `disable-model-invocation: true`，Codex 写 `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false`。WorkBuddy 用自己 `settings.json` 里的 `skillOverrides`。
3. 在 `targets` 的各目录里，为每个技能的 `to` 列表建软链。从清单删掉的技能，下次运行会删掉对应软链；真实目录和别人建的软链不会动。

启用与禁用只看软链在不在。`~/.agents/skills` 会被 Codex、Gemini CLI 等多家扫描，放进 `agents` 等于对它们全部启用；只想给 Claude 用就只写 `claude`。只在某个项目里用的技能，可以在 `targets` 里加上项目目录（如 `"swe": "~/Workspace/xxx/.claude/skills"`）。

| 技能 | 来源 | 说明 |
| --- | --- | --- |
| `godbolt` | 自写 | Compiler Explorer 编译、架构选择和短链接，脚本 `ce_compile.py` |
| `swebench` | 自写 | 查询 SWE-bench 实例元数据，脚本 `scripts/query_instance.py` |
| `academic-paper-review` | 自写 | 按个人风格批量起草 HotCRP 审稿；`REVIEW_DIR` 指向审稿材料目录 |
| `excalidraw` | [Agents365-ai/365-skills](https://github.com/Agents365-ai/365-skills/tree/main/plugins/excalidraw/skills/excalidraw-skill) | 生成 `.excalidraw` 图并导出 SVG/PNG；SVG 走 kroki.io |
| `ara-compiler` | [ARA-Labs/Agent-Native-Research-Artifact](https://github.com/ARA-Labs/Agent-Native-Research-Artifact/tree/main/skills/compiler) | 把论文、代码、日志编译成 ARA；上游名为 `compiler` |

升级远程技能：把 `rev` 改成新的 commit 再运行脚本。
