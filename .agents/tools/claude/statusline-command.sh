#!/usr/bin/env bash
# Claude Code status line — mirrors a Starship-style prompt
input=$(cat)

user=$(whoami)
host=$(hostname -s)
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // ""')
# Abbreviate $HOME to ~
cwd="${cwd/#$HOME/\~}"

# Git branch (skip optional locks to avoid contention)
branch=""
if git_root=$(GIT_OPTIONAL_LOCKS=0 git -C "$(echo "$input" | jq -r '.workspace.current_dir // .cwd // "."')" rev-parse --show-toplevel 2>/dev/null); then
  branch=$(GIT_OPTIONAL_LOCKS=0 git -C "$git_root" symbolic-ref --short HEAD 2>/dev/null \
           || GIT_OPTIONAL_LOCKS=0 git -C "$git_root" rev-parse --short HEAD 2>/dev/null)
fi

model=$(echo "$input" | jq -r '.model.display_name // ""')

# Context remaining (only shown after first API call)
ctx=""
remaining=$(echo "$input" | jq -r '.context_window.remaining_percentage // empty')
if [ -n "$remaining" ]; then
  ctx=$(printf " ctx:%.0f%%" "$remaining")
fi

# Rate limits (claude.ai subscribers)
limits=""
five=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
week=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')
[ -n "$five" ] && limits=" 5h:$(printf '%.0f' "$five")%"
[ -n "$week" ] && limits="$limits 7d:$(printf '%.0f' "$week")%"

# Build the line with ANSI colours (dimmed-friendly)
printf '\033[32m%s@%s\033[0m \033[34m%s\033[0m' "$user" "$host" "$cwd"
[ -n "$branch" ] && printf ' \033[35m(%s)\033[0m' "$branch"
[ -n "$model"  ] && printf ' \033[36m%s\033[0m' "$model"
printf '%s%s\n' "$ctx" "$limits"
