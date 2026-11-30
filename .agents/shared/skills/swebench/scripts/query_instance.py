#!/usr/bin/env python3
"""Query one SWE-bench instance and print human-readable metadata."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable


DEFAULT_DATASETS = [
    "princeton-nlp/SWE-bench_Verified",
    "princeton-nlp/SWE-bench_Lite",
    "princeton-nlp/SWE-bench",
]

DEFAULT_SPLITS = ["test", "dev", "validation", "train"]


def load_dataset_stream(dataset_name: str, split: str) -> Iterable[dict[str, Any]]:
    try:
        from datasets import load_dataset
    except ImportError:
        sys.exit(
            "Missing dependency: datasets. Run with "
            "`uv run --with datasets python query_instance.py ...`."
        )

    return load_dataset(dataset_name, split=split, streaming=True)


def parse_jsonish_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if not isinstance(value, str):
        return [value]
    stripped = value.strip()
    if not stripped:
        return []
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        return [stripped]
    if isinstance(parsed, list):
        return parsed
    return [parsed]


def truncate(text: Any, limit: int) -> str:
    if text is None:
        return ""
    value = str(text)
    if limit <= 0 or len(value) <= limit:
        return value
    return value[:limit].rstrip() + f"\n\n[truncated to {limit} chars]"


def diff_summary(diff_text: Any) -> dict[str, Any]:
    text = "" if diff_text is None else str(diff_text)
    files: list[str] = []
    added = 0
    removed = 0
    hunks = 0
    for line in text.splitlines():
        if line.startswith("diff --git "):
            match = re.search(r" b/(\S+)$", line)
            files.append(match.group(1) if match else line)
        elif line.startswith("@@"):
            hunks += 1
        elif line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    return {
        "files": files,
        "file_count": len(files),
        "hunks": hunks,
        "added_lines": added,
        "removed_lines": removed,
        "chars": len(text),
    }


def iter_dataset_names(raw: str) -> list[str]:
    if raw == "auto":
        return DEFAULT_DATASETS
    return [item.strip() for item in raw.split(",") if item.strip()]


def iter_split_names(raw: str) -> list[str]:
    if raw == "auto":
        return DEFAULT_SPLITS
    return [item.strip() for item in raw.split(",") if item.strip()]


def find_instance(
    instance_id: str,
    dataset_names: list[str],
    split_names: list[str],
    contains: bool,
) -> tuple[dict[str, Any], str, str]:
    errors: list[str] = []
    for dataset_name in dataset_names:
        for split_name in split_names:
            try:
                stream = load_dataset_stream(dataset_name, split_name)
                for row in stream:
                    row_id = str(row.get("instance_id", ""))
                    matched = instance_id in row_id if contains else row_id == instance_id
                    if matched:
                        return dict(row), dataset_name, split_name
            except Exception as exc:  # Keep trying other candidates.
                errors.append(f"{dataset_name}:{split_name}: {exc}")
    details = "\n".join(errors[-8:])
    raise SystemExit(
        f"Instance not found: {instance_id}\n"
        f"Searched datasets={dataset_names}, splits={split_names}."
        + (f"\nRecent load errors:\n{details}" if details else "")
    )


def make_record(row: dict[str, Any], dataset_name: str, split_name: str) -> dict[str, Any]:
    fail_to_pass = parse_jsonish_list(row.get("FAIL_TO_PASS"))
    pass_to_pass = parse_jsonish_list(row.get("PASS_TO_PASS"))
    return {
        "source_dataset": dataset_name,
        "source_split": split_name,
        "instance_id": row.get("instance_id"),
        "repo": row.get("repo"),
        "version": row.get("version"),
        "base_commit": row.get("base_commit"),
        "environment_setup_commit": row.get("environment_setup_commit"),
        "created_at": row.get("created_at"),
        "difficulty": row.get("difficulty"),
        "problem_statement": row.get("problem_statement"),
        "hints_text": row.get("hints_text"),
        "FAIL_TO_PASS": fail_to_pass,
        "PASS_TO_PASS": pass_to_pass,
        "patch_summary": diff_summary(row.get("patch")),
        "test_patch_summary": diff_summary(row.get("test_patch")),
        "patch": row.get("patch"),
        "test_patch": row.get("test_patch"),
        "raw": row,
    }


def format_tests(title: str, tests: list[Any], max_tests: int | None = None) -> str:
    lines = [f"### {title}", "", f"Count: {len(tests)}"]
    shown_tests = tests if max_tests is None else tests[:max_tests]
    for test in shown_tests:
        lines.append(f"- `{test}`")
    if max_tests is not None and len(tests) > max_tests:
        lines.append(f"- ... {len(tests) - max_tests} more")
    return "\n".join(lines)


def format_diff_summary(title: str, summary: dict[str, Any]) -> str:
    files = summary["files"]
    lines = [
        f"### {title}",
        "",
        (
            f"Files: {summary['file_count']}; hunks: {summary['hunks']}; "
            f"+{summary['added_lines']} / -{summary['removed_lines']}; "
            f"{summary['chars']} chars"
        ),
    ]
    for path in files[:12]:
        lines.append(f"- `{path}`")
    if len(files) > 12:
        lines.append(f"- ... {len(files) - 12} more")
    return "\n".join(lines)


def format_compact_markdown(record: dict[str, Any], args: argparse.Namespace) -> str:
    parts = [
        f"# SWE-bench Instance: {record.get('instance_id')}",
        "",
        "## Source",
        "",
        f"- Dataset: `{record['source_dataset']}`",
        f"- Split: `{record['source_split']}`",
        f"- Repo: `{record.get('repo')}`",
        f"- Version: `{record.get('version')}`",
        f"- Base commit: `{record.get('base_commit')}`",
        f"- Environment setup commit: `{record.get('environment_setup_commit')}`",
        f"- Created at: `{record.get('created_at')}`",
        f"- Difficulty: `{record.get('difficulty')}`",
        "",
        "## Problem Statement",
        "",
        truncate(record.get("problem_statement"), args.problem_chars),
    ]
    hints = truncate(record.get("hints_text"), args.hints_chars)
    if hints:
        parts.extend(["", "## Hints", "", hints])
    parts.extend(
        [
            "",
            "## Tests",
            "",
            format_tests("FAIL_TO_PASS", record["FAIL_TO_PASS"], args.max_tests),
            "",
            format_tests("PASS_TO_PASS", record["PASS_TO_PASS"], args.max_tests),
            "",
            "## Patch Summaries",
            "",
            format_diff_summary("Reference patch", record["patch_summary"]),
            "",
            format_diff_summary("Test patch", record["test_patch_summary"]),
        ]
    )
    return "\n".join(parts).rstrip() + "\n"


def format_full_markdown(record: dict[str, Any]) -> str:
    raw = record.get("raw") or {}
    known_fields = {
        "instance_id",
        "repo",
        "version",
        "base_commit",
        "environment_setup_commit",
        "created_at",
        "difficulty",
        "problem_statement",
        "hints_text",
        "FAIL_TO_PASS",
        "PASS_TO_PASS",
        "patch",
        "test_patch",
    }
    extra = {key: raw[key] for key in sorted(raw) if key not in known_fields}
    parts = [
        f"# SWE-bench Instance: {record.get('instance_id')}",
        "",
        "## Source",
        "",
        f"- Dataset: `{record['source_dataset']}`",
        f"- Split: `{record['source_split']}`",
        f"- Repo: `{record.get('repo')}`",
        f"- Version: `{record.get('version')}`",
        f"- Base commit: `{record.get('base_commit')}`",
        f"- Environment setup commit: `{record.get('environment_setup_commit')}`",
        f"- Created at: `{record.get('created_at')}`",
        f"- Difficulty: `{record.get('difficulty')}`",
        "",
        "## Problem Statement",
        "",
        str(record.get("problem_statement") or ""),
    ]
    hints = str(record.get("hints_text") or "")
    parts.extend(["", "## Hints", "", hints if hints else "(empty)"])
    parts.extend(
        [
            "",
            "## Tests",
            "",
            format_tests("FAIL_TO_PASS", record["FAIL_TO_PASS"]),
            "",
            format_tests("PASS_TO_PASS", record["PASS_TO_PASS"]),
            "",
            "## Patch Summaries",
            "",
            format_diff_summary("Reference patch", record["patch_summary"]),
            "",
            format_diff_summary("Test patch", record["test_patch_summary"]),
            "",
            "## Reference Patch",
            "",
            "```diff",
            str(record.get("patch") or ""),
            "```",
            "",
            "## Test Patch",
            "",
            "```diff",
            str(record.get("test_patch") or ""),
            "```",
        ]
    )
    if extra:
        parts.extend(
            [
                "",
                "## Extra Fields",
                "",
                "```json",
                json.dumps(extra, indent=2, sort_keys=True, ensure_ascii=False),
                "```",
            ]
        )
    return "\n".join(parts).rstrip() + "\n"


def format_markdown(record: dict[str, Any], args: argparse.Namespace) -> str:
    if args.view in {"compact", "summary"}:
        return format_compact_markdown(record, args)
    return format_full_markdown(record)


def safe_name(value: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value)).strip("_") or "instance"


def save_outputs(record: dict[str, Any], markdown: str, save_dir: Path) -> tuple[Path, Path]:
    save_dir.mkdir(parents=True, exist_ok=True)
    stem = safe_name(record.get("instance_id"))
    json_path = save_dir / f"{stem}.json"
    md_path = save_dir / f"{stem}.md"
    json_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    md_path.write_text(markdown)
    return json_path, md_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Query one SWE-bench instance and print human-readable metadata."
    )
    parser.add_argument("instance_id", help="Exact SWE-bench instance_id to query")
    parser.add_argument(
        "--dataset",
        default="auto",
        help=(
            "Dataset name, comma-separated names, or 'auto'. "
            "Default: auto over Verified, Lite, full SWE-bench."
        ),
    )
    parser.add_argument(
        "--split",
        default="test",
        help="Split name, comma-separated names, or 'auto'. Default: test.",
    )
    parser.add_argument(
        "--view",
        choices=["full", "compact", "summary", "json"],
        default="full",
        help="Output format/detail. Default: full. 'summary' is an alias for compact.",
    )
    parser.add_argument("--contains", action="store_true", help="Allow substring id match")
    parser.add_argument("--problem-chars", type=int, default=2400, help="Compact view problem truncation")
    parser.add_argument("--hints-chars", type=int, default=1200, help="Compact view hints truncation")
    parser.add_argument("--max-tests", type=int, default=12, help="Compact view max tests per list")
    parser.add_argument("--save", action="store_true", help="Write local JSON and Markdown artifacts")
    parser.add_argument(
        "--save-dir",
        default="swebench_metadata",
        help="Directory for artifacts when --save is set. Default: swebench_metadata.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    row, dataset_name, split_name = find_instance(
        args.instance_id,
        iter_dataset_names(args.dataset),
        iter_split_names(args.split),
        args.contains,
    )
    record = make_record(row, dataset_name, split_name)
    markdown = format_markdown(record, args)
    if args.save:
        json_path, md_path = save_outputs(record, markdown, Path(args.save_dir))
        record["saved_json"] = str(json_path)
        record["saved_markdown"] = str(md_path)
    if args.view == "json":
        print(json.dumps(record, indent=2, sort_keys=True))
    else:
        print(markdown)
        if args.save:
            print(f"\nSaved JSON: {json_path}")
            print(f"Saved Markdown: {md_path}")


if __name__ == "__main__":
    main()
