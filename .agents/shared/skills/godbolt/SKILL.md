---
name: godbolt
description: |
  Compile C/C++ on Compiler Explorer (godbolt.org) to get assembly output and shareable shortlinks.
  Auto-detects architecture from flag names or filename. Supports specific clang versions (14/18/20/trunk).
  Single-file and batch JSON modes — batch is designed for subagent orchestration.

  TRIGGERS: godbolt, compiler explorer, compile to assembly, CE shortlink, godbolt shortlink,
  compile with clang, assembly output, NTT assembly, crypto asm, mq_montymul assembly
argument-hint: "<source_file> [--version 18] [--arch ARCH] [--opt OPT] [--compare-with OPT] | --batch input.json [--output out.json] | --from-link ID_OR_URL"
allowed-tools: Read, Write, Bash(python3 *)
metadata:
  author: user
  version: "2.0.0"
  tags: [compilers, assembly, godbolt, clang, reverse-engineering, security]
---

# Godbolt Compiler Explorer

Compile C/C++ via Compiler Explorer (godbolt.org) and return assembly + shortlinks.

Set `SKILL_DIR` to the absolute directory containing this `SKILL.md`. The helper is `ce_compile.py` in that directory.

---

## What is "trunk" vs a version?

**trunk** = the HEAD commit of the clang git repo (nightly build). Always the most recent
code, but not a stable release. CE names it `armv8-cclang-trunk` / `cclang_trunk`.

**versioned** = a specific release like clang 18.1.0. CE IDs follow the pattern
`{arch_prefix}clang{major}{minor}{patch}`:

| You say | CE resolves to (AArch64 / x86-64) |
|---------|-----------------------------------|
| `--version trunk` (default) | `armv8-cclang-trunk` / `cclang_trunk` |
| `--version 14` | `armv8-cclang1400` / `cclang1400` |
| `--version 18` | `armv8-cclang1810` / `cclang1810` |
| `--version 20` | `armv8-cclang2010` / `cclang2010` |
| `--version 22` | `armv8-cclang2210` / `cclang2210` |

The helper queries CE's live compiler list to find the best match — so if clang 18 has
`18.1.0`, asking for `--version 18` gives you `*1810`, not just `*1800`.

Use trunk for research (catches latest optimizations); use versioned when you need
reproducibility or are targeting a specific deployment environment.

---

## Arch → CE compiler mapping

| Arch | Default compiler (trunk) | Versioned prefix |
|------|--------------------------|-----------------|
| AARCH64 | `armv8-cclang-trunk` | `armv8-cclang` |
| X8664 | `cclang_trunk` | `cclang` |
| X8632 | `cclang_trunk` + `-m32 -march=i386` | `cclang` |
| I686 | `cclang_trunk` + `-m32 -march=i686` | `cclang` |
| ARM | `armv7-cclang-trunk` | `armv7-cclang` |
| MIPS64/MIPS32 | `mips-cclang1701` | `mips-cclang` |
| MIPS32EL | `mipsel-cclang2210` | `mipsel-cclang` |
| RISCV | `cclang_trunk` + `-target riscv64-linux-gnu` | `cclang` |

**Arch auto-detection order:**
1. `--arch` flag (explicit)
2. Flag name: `--aarch64-*` → AARCH64, `--x86-*` → X8664, `--arm-*` → ARM, etc.
3. Filename: `aarch64-foo.c` → AARCH64, `x86_64-bar.c` → X8664, etc.

---

## Optimization string format

```
O3                                → -O3
O3--aarch64-stress-promote-const  → -O3 -mllvm --aarch64-stress-promote-const
O0                                → -O0 -Xclang -disable-O0-optnone
O2-fno-vectorize                  → -O2 -fno-vectorize
O3-flag1,-flag2,--mllvm-flag      → -O3 -flag1 -flag2 -mllvm --mllvm-flag
--some-mllvm-flag                 → -mllvm --some-mllvm-flag
```

Flags starting with `--` automatically get `-mllvm` prepended.

---

## Mode 1: Single file

```bash
python3 "$SKILL_DIR/ce_compile.py" <source_file> [OPTIONS]
```

| Option | Description |
|--------|-------------|
| `--version 18` | Use clang 18 (or any major version; default: trunk) |
| `--arch AARCH64` | Override arch detection |
| `--opt O3--some-flag` | Override optimization string |
| `--compare-with O3` | Add another compiler pane to the generated shortlink with this optimization string; may be repeated |
| `--compiler armv8-cclang1810` | Override compiler ID directly |
| `--lang c\|c++` | Language (default: c) |
| `--all-opts` | Compile every opt variant from file metadata |
| `--shortlink-only` | Skip assembly dump, only print shortlinks |
| `--asm-lines N` | Assembly lines to show (default: 20) |
| `--output results.json` | Save full results (incl. all asm) to JSON |

Source file metadata (if present) is auto-parsed:
```c
/* FLAG: --aarch64-stress-promote-const
 * Optimization: O3--flag|O1--other|O3-fno-vectorize
 * Reported at: vrfy.c:796:16
 */
```
When `--opt` is omitted, picks the first optimization variant that contains the FLAG.

---

## Mode 2: Batch JSON (for subagent orchestration)

```bash
python3 "$SKILL_DIR/ce_compile.py" --batch input.json --output results.json
```

**input.json** — array of compile requests:
```json
[
  {
    "id": "task-label",
    "source_file": "/path/to/file.c",
    "flag": "--aarch64-stress-promote-const",
    "opt": "O3--aarch64-stress-promote-const",
    "compare_with": "O3",
    "reported_source_text": "        w += Q & -(w >> 31);",
    "arch": "AARCH64",
    "version": "18",
    "lang": "c"
  },
  {
    "id": "inline-source",
    "source": "int f(int x) { return x * x; }",
    "arch": "X8664",
    "opt": "O3",
    "version": "20"
  }
]
```

All fields except `source_file` (or `source`) are optional — the helper infers arch from
the flag name, defaults version to trunk, and defaults opt to O3.
`compare_with` is optional; when present, the generated shortlink opens additional
compiler pane(s) for side-by-side ASM comparison. It can be a string or an array.
`reported_source_text` is optional; when present, it is prepended to the source as a
comment labeled `CT-violated expression` before compilation and shortlink creation.

**output** — one result per input entry:
```json
[
  {
    "id": "task-label",
    "compiler": "armv8-cclang1810",
    "flags": "-O3 -mllvm --aarch64-stress-promote-const",
    "shortlink": "https://godbolt.org/z/...",
    "return_code": 0,
    "asm_line_count": 3143,
    "asm": ["func:", "  add w0, w1, w0", ...],
    "stderr": []
  }
]
```

---

## Mode 3: Audit an existing shortlink (`--from-link`)

CE has no endpoint that returns assembly directly for a shortlink id. `/api/shortlinkinfo/<id>`
returns the stored source, compiler, and options, so `--from-link` fetches that state and
recompiles it:

```bash
python3 "$SKILL_DIR/ce_compile.py" --from-link Y8jnWbbc8 --output asm.json
# accepts a bare id or a full URL:
python3 "$SKILL_DIR/ce_compile.py" --from-link https://godbolt.org/z/Y8jnWbbc8
```

It uses the first session and first compiler pane from the stored state. `--output` writes
a JSON object with `from_link`, `compiler`, `flags`, `source_bytes`, `return_code`, `asm`,
`stderr`, and the full `source`.

---

## Subagent orchestration pattern

When the user provides a list of (flag, source_file) pairs and asks to compile all of them:

1. **Collect inputs** — read each source file, build the batch JSON
2. **Write `batch.json`** to disk
3. **Run the helper** once (serial) or spawn subagents for parallelism:

**Serial** (simplest — one process, all in sequence):
```bash
python3 "$SKILL_DIR/ce_compile.py" \
  --batch batch.json --output results.json --shortlink-only
```

**Parallel subagents** — spawn one Agent per entry with a prompt like:
```
Run: python3 "$SKILL_DIR/ce_compile.py" \
  <source_file> --flag <flag> --version 18 --shortlink-only
Report back: shortlink, compiler, flags, return_code.
```
Aggregate the returned shortlinks into a summary table.

---

## What to report

Always include:
- **Shortlink** — `godbolt.org/z/...` (the primary output)
- **Compiler + flags** — exact configuration used
- **Return code** — 0 = success
- **Assembly highlight** — note interesting patterns (e.g. `_PromotedConst` label from
  `--aarch64-stress-promote-const`, vectorized loops, unrolled iterations)
- **Stderr** — warnings or errors if any

---

## Examples

```bash
# Auto-detect everything from filename + metadata
python3 "$SKILL_DIR/ce_compile.py" aarch64-stress-promote-const.c

# Clang 18 instead of trunk
python3 "$SKILL_DIR/ce_compile.py" aarch64-stress-promote-const.c --version 18

# Explicit arch + opt
python3 "$SKILL_DIR/ce_compile.py" myfile.c --arch X8664 --opt O2-fno-vectorize

# Open one shortlink with two compiler panes for side-by-side ASM comparison
python3 "$SKILL_DIR/ce_compile.py" myfile.c \
  --arch X8664 --opt O3--some-flag --compare-with O3

# Audit an existing shortlink by recompiling its stored source/options
python3 "$SKILL_DIR/ce_compile.py" --from-link Y8jnWbbc8 --output asm.json

# All 30 opt variants, save results
python3 "$SKILL_DIR/ce_compile.py" aarch64-stress-promote-const.c \
  --all-opts --shortlink-only --output all_variants.json

# Batch from JSON
python3 "$SKILL_DIR/ce_compile.py" \
  --batch tasks.json --output results.json --shortlink-only
```
