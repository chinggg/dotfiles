---
name: swebench
description: Query and summarize metadata for specific SWE-bench instances in a human-readable, context-efficient form. Use when a task mentions SWE-bench, SWE-bench Lite, SWE-bench Verified, an instance id such as django__django-12345, or asks to inspect benchmark fields such as repo, base_commit, problem_statement, hints, FAIL_TO_PASS, PASS_TO_PASS, patch, or test_patch before coding or evaluation.
---

# SWE-bench

## Overview

Use this skill to inspect one SWE-bench instance in a faithful, human-readable form. Prefer the bundled query script for reliable dataset lookup, complete Markdown metadata, and optional saved raw metadata.

## Quick Start

Set `SKILL_DIR` to the absolute directory containing this `SKILL.md`. Run its script through `uv` to isolate the `datasets` dependency:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" astropy__astropy-12907
```

By default the script:

- Searches `princeton-nlp/SWE-bench_Verified`, then Lite, then full SWE-bench.
- Reads the `test` split unless `--split` is provided.
- Prints complete Markdown metadata, including full `patch` and `test_patch`.
- Does not write local files unless `--save` is set.

## Common Commands

Query a known dataset explicitly:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" django__django-11099 --dataset princeton-nlp/SWE-bench_Lite
```

Use compact mode only when the instance is unusually large or the caller asks for a preview:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" astropy__astropy-12907 --view compact
```

Save raw JSON and full-patch Markdown artifacts:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" astropy__astropy-12907 --save --save-dir swebench_metadata
```

Emit machine-readable JSON:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" astropy__astropy-12907 --view json
```

Search across common splits:

```bash
uv run --with datasets python "$SKILL_DIR/scripts/query_instance.py" astropy__astropy-12907 --split auto
```

## Output Guidance

Use the default full view for normal metadata lookup. It preserves the complete problem statement, hints, all tests, full reference patch, full test patch, and extra dataset fields if present. Use `--view compact` only for very large outliers or quick previews; compact mode truncates problem/hints, limits displayed tests, and replaces patch bodies with diff summaries.

Use `--save` when the user wants local artifacts or auditability. Saved Markdown matches the selected view. If the user asks where results are, report the `.json` and `.md` paths printed by the script.

Observed test-split sizes are usually context-safe for one instance: median complete Markdown is about 8.5k chars for Lite, 9.7k chars for Verified, and 11.9k chars for full SWE-bench. Outliers can be much larger, so switch to compact mode when output size itself becomes the problem.

For metadata-only lookup, prefer `datasets` over the PyPI `swebench` package: `swebench` is useful for harness/evaluation workflows, but it depends on `datasets` plus heavier Docker/Modal/inference tooling and its dataset loader materializes the split before filtering instance ids.

## Resources

- `scripts/query_instance.py`: Query one instance and format complete or compact metadata.
- `references/datasets.md`: Dataset names, common fields, and interpretation notes. Read it when choosing a dataset variant or interpreting fields.
