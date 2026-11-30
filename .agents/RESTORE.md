# Restore agent configuration

Use [`restore.json`](restore.json) as the plan. All `source` paths are relative to this directory. The `tools` section is the baseline. The `skills` section points to the skill manifest and its sync script. The `optional` section describes integrations that need a compatible client, installed tools, account access, or project files. Restore only the clients and additions in the user's request.

## Resolve destinations

- Use the current user's home for `~/`. Resolve `${CODEX_DIR}` from `CODEX_HOME` or `~/.codex`, and `${CLAUDE_DIR}` from `CLAUDE_CONFIG_DIR` or `~/.claude`.
- For Gemini CLI, use `.gemini` under `GEMINI_CLI_HOME` when set and check `context.fileName` for a custom profile filename. Antigravity uses its own native path. Deduplicate identical targets only after resolving them.
- Determine `${WORKBUDDY_ACCOUNT_DIR}` from the active local account after first sign-in, such as `~/.workbuddy/user-<account-id>-personal`. If the account is ambiguous, leave the profile pending. Apply macOS editor settings only for the installed App or IDE named by the target.

## Apply

1. Inspect the installed clients and their existing files. Resolve the requested operations and compare with existing settings. If asked for a plan, stop here and report the diffs and pending prerequisites. For an actual restore, use the native CLI or UI where it can make the intended change. Otherwise use the operations below.
2. `profile` inserts or updates one block bounded by `<!-- config_agents:profile:start -->` and `<!-- config_agents:profile:end -->`. Use `AGENTS.md` by default and `AGENTS-zh.md` if requested. Preserve existing text and frontmatter. If the exact profile is already present, avoid duplication. Flag contradictory existing rules or an active Codex `AGENTS.override.md`.
3. `merge` selects only the JSON Pointer paths in `pick` from the source, treating TOML tables as objects. Merge objects by key and preserve unrelated fields. Keep `false` values. Treat selected lists as complete values only when compatible. Preserve secrets, comments, and settings not in scope. Do not fall back to copying the source file when a client rejects a field or its format.
4. `keybindings` adds missing entries by `(command, key)`. Preserve existing bindings and report key conflicts. For skills, run `python3 shared/sync-skills.py --dry-run`, review the plan, then run it without the flag. Choose agents by editing `targets` and each skill's `to` list in `shared/skills.json`; do not copy skill directories by hand.
5. For optional additions, inspect the corresponding tool README and verify each prerequisite on the new machine. Treat inventories as inputs to each tool's native installation flow. Resolve executables and placeholders before enabling an MCP or hook. Stage scripts before adding hook registrations and keep existing registrations. Use the native auth flow for secrets. Report an unavailable addition and continue independent work.

## Verify

- Parse the files you changed and read back the selected keys and profile once. Verify discovery in the client, for example Codex `mcp list` for registered MCPs, Claude Code `/status` or `/memory`, Gemini CLI `/memory show`, Antigravity `/mcp` or its Customizations panel, and CodeBuddy `/memory`. A registration list confirms discovery. Service connectivity requires its own check.
- Recheck the plan against the resulting files. A second restore should add no duplicate profile blocks, shortcuts, skills, or MCP definitions. Report applied settings, skipped or conflicting items, and any login or verification still pending.
