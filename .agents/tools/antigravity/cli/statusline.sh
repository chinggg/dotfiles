#!/bin/bash
# Read stdin
INPUT=$(cat)

# Extract and format fields using a single jq call for performance, saving 3 awk forks
eval "$(jq -r '
def format_tokens(val):
  if (val == null or val == 0) then "0"
  else
    (val | tonumber) as $n |
    if $n >= 1000000000 then
      "\(( ($n / 1000000000 * 100 | round) / 100 ))B"
    elif $n >= 1000000 then
      "\(( ($n / 1000000 * 100 | round) / 100 ))M"
    elif $n >= 1000 then
      "\(( ($n / 1000 * 100 | round) / 100 ))K"
    else
      "\($n)"
    end
  end;

{
  model: (.model.display_name // "Unknown"),
  cost: (.cost.total_cost_usd // 0),
  context_pct: (.context_window.used_percentage // 0),
  context_size: format_tokens(.context_window.context_window_size // 0),
  limit_pct: (.rate_limits.five_hour.used_percentage // .rate_limits.seven_day.used_percentage // null),
  in_tokens: format_tokens(.context_window.total_input_tokens // 0),
  out_tokens: format_tokens(.context_window.total_output_tokens // 0),
  cwd: (.cwd // ""),
  agent: (.agent.name // ""),
  plan_tier: (.plan_tier // "")
} | [
  @sh "MODEL=\(.model)",
  @sh "COST=\(.cost)",
  @sh "CONTEXT_PCT=\(.context_pct)",
  @sh "CONTEXT_SIZE_FMT=\(.context_size)",
  @sh "LIMIT_PCT=\(.limit_pct)",
  @sh "IN_TOKENS_FMT=\(.in_tokens)",
  @sh "OUT_TOKENS_FMT=\(.out_tokens)",
  @sh "CWD=\(.cwd)",
  @sh "AGENT=\(.agent)",
  @sh "PLAN_TIER=\(.plan_tier)"
] | join("\n")
' <<<"$INPUT")"

# Format context percentage
CONTEXT_FMT=$(LC_NUMERIC=C printf "%.2f" "$CONTEXT_PCT" 2>/dev/null || echo "$CONTEXT_PCT")

# Retrieve git branch dynamically using CWD
BRANCH=""
if [ -n "$CWD" ] && [ "$CWD" != "null" ] && [ -d "$CWD" ]; then
  BRANCH=$(git -C "$CWD" rev-parse --abbrev-ref HEAD 2>/dev/null)
fi

# Build branch and agent info string dynamically
INFO=""
if [ -n "$BRANCH" ] && [ "$BRANCH" != "null" ]; then
  INFO="$INFO │ 🌿 $BRANCH"
fi
if [ -n "$AGENT" ] && [ "$AGENT" != "null" ]; then
  INFO="$INFO (👤 $AGENT)"
fi

# Build plan tier indicator dynamically
PLAN_PART=""
if [ -n "$PLAN_TIER" ] && [ "$PLAN_TIER" != "null" ]; then
  PLAN_PART=" │ 🏆 $PLAN_TIER"
fi

# Format and conditionally display cost (maintaining micro-cost precision while stripping trailing zeros)
COST_PART=""
if [ -n "$COST" ] && [ "$COST" != "0" ] && [ "$COST" != "null" ]; then
  COST_FMT=$(LC_NUMERIC=C printf "%.6f" "$COST" 2>/dev/null | sed -E 's/(\.[0-9]*[1-9])0+$/\1/; s/\.0+$//' || echo "$COST")
  COST_PART=" │ 💰 $COST_FMT"
fi

# Dynamic Quota percentage OR Static Limit Tips based on Plan Tier
QUOTA_PART=""
if [ -n "$LIMIT_PCT" ] && [ "$LIMIT_PCT" != "null" ]; then
  LIMIT_FMT=$(LC_NUMERIC=C printf "%.2f" "$LIMIT_PCT" 2>/dev/null || echo "$LIMIT_PCT")
  QUOTA_PART=" │ 📊 Quota: $LIMIT_FMT%"
else
  if [ "$PLAN_TIER" = "Google AI Pro" ]; then
    QUOTA_PART=" │ ⚠️ Limit: 15 RPM / 1.5K RPD"
  elif [ "$PLAN_TIER" = "Google AI Studio" ]; then
    QUOTA_PART=" │ ⚠️ Limit: 360 RPM / 4M TPM"
  fi
fi

# Print final formatted output (with plan, cost, and quota moved to the end)
printf "🤖 %s%s │ 🧠 Context: %s%% / %s │ In: %s │ Out: %s%s%s%s\n" \
  "$MODEL" "$INFO" "$CONTEXT_FMT" "$CONTEXT_SIZE_FMT" "$IN_TOKENS_FMT" "$OUT_TOKENS_FMT" \
  "$PLAN_PART" "$COST_PART" "$QUOTA_PART"
