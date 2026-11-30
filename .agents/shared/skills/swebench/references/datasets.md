# SWE-bench Dataset Notes

Common Hugging Face datasets:

- `princeton-nlp/SWE-bench_Verified`: human-verified subset, usually `test` split.
- `princeton-nlp/SWE-bench_Lite`: smaller benchmark subset, usually `test` split.
- `princeton-nlp/SWE-bench`: full benchmark, usually `test` split.

Common fields:

- `instance_id`: benchmark id, commonly `<owner>__<repo>-<number>`.
- `repo`: GitHub repository, such as `django/django`.
- `base_commit`: checkout commit for reproducing the issue.
- `environment_setup_commit`: commit used for environment setup when present.
- `problem_statement`: issue text to solve.
- `hints_text`: additional hints, often empty.
- `FAIL_TO_PASS`: tests expected to fail before the fix and pass after it.
- `PASS_TO_PASS`: regression tests expected to pass before and after the fix.
- `patch`: reference solution patch. Avoid loading it before attempting an unbiased solve unless the user explicitly wants metadata including the gold patch.
- `test_patch`: evaluation test changes.
- `created_at`, `version`, `difficulty`: auxiliary metadata, present in some dataset variants.

Use `--dataset` to avoid ambiguous lookups when the same `instance_id` exists in multiple variants. The default `--view full` prints complete human-readable metadata, including full `patch` and `test_patch`. Use `--view compact` only for unusually large outliers or quick previews. Use `--save` to write JSON plus Markdown artifacts.

Prefer direct `datasets` access for metadata lookup. The official PyPI `swebench` package is better for harness/evaluation flows, but it brings heavier dependencies and wraps `datasets.load_dataset` rather than providing a lighter single-instance metadata API.
