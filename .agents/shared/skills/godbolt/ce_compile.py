#!/usr/bin/env python3
"""Compiler Explorer (godbolt.org) CLI helper.

Modes:
  Single file:  ce_compile.py <source_file> [options]
  Batch JSON:   ce_compile.py --batch <input.json> [--output results.json]
  From link:    ce_compile.py --from-link <id-or-url> [--output asm.json]

Batch input format (one entry per subagent item):
  [
    {
      "source_file": "/path/to/file.c",   # path OR inline "source"
      "source": "int f() { ... }",        # inline source (alternative to source_file)
      "flag": "--aarch64-stress-promote-const",
      "opt": "O3--aarch64-stress-promote-const",  # optional; inferred if absent
      "reported_source_text": "        w += Q & -(w >> 31);",   # optional; prepended as a comment
      "arch": "AARCH64",                  # optional; inferred from flag/filename if absent
      "version": "18",                    # optional; "trunk" or major version number
      "lang": "c",                        # optional; default "c"
      "id": "my-label"                    # optional; echoed in output for tracking
    },
    ...
  ]
"""

import argparse
import json
import sys
import urllib.request
import urllib.error
from typing import Optional

CE_BASE = "https://godbolt.org"

# Arch -> (trunk_compiler_id, arch_prefix_for_versioned, extra_flags)
# arch_prefix: the part before "clang{version}" in versioned IDs
ARCH_COMPILER_MAP = {
    "AARCH64":  ("armv8-cclang-trunk",  "armv8-cclang",   ""),
    "X8664":    ("cclang_trunk",        "cclang",          ""),
    "X8632":    ("cclang_trunk",        "cclang",          "-m32 -march=i386"),
    "I686":     ("cclang_trunk",        "cclang",          "-m32 -march=i686"),
    "ARM":      ("armv7-cclang-trunk",  "armv7-cclang",    ""),
    "MIPS64":   ("mips-cclang1701",     "mips-cclang",     ""),
    "MIPS32":   ("mips-cclang1701",     "mips-cclang",     ""),
    "MIPS32EL": ("mipsel-cclang2210",   "mipsel-cclang",   ""),
    "RISCV":    ("cclang_trunk",        "cclang",          "-target riscv64-linux-gnu"),
}

# Arch hints in flag names (checked before filename hints)
FLAG_ARCH_HINTS = [
    ("aarch64",  "AARCH64"),
    ("arm64",    "AARCH64"),
    ("armv8",    "AARCH64"),
    ("armv7",    "ARM"),
    ("x86-64",   "X8664"),
    ("x86_64",   "X8664"),
    ("x86",      "X8632"),
    ("i686",     "I686"),
    ("i386",     "X8632"),
    ("riscv",    "RISCV"),
    ("mips64",   "MIPS64"),
    ("mipsel",   "MIPS32EL"),
    ("mips",     "MIPS32"),
]

# Arch hints in filenames (same list, ordered longest-first to avoid "arm" matching "aarch64")
FILENAME_ARCH_HINTS = FLAG_ARCH_HINTS


def infer_arch_from_flag(flag: str) -> Optional[str]:
    """Guess arch from an mllvm flag name, e.g. --aarch64-stress-promote-const → AARCH64."""
    lower = flag.lower()
    for hint, arch in FLAG_ARCH_HINTS:
        if hint in lower:
            return arch
    return None


def infer_arch_from_filename(path: str) -> Optional[str]:
    name = path.lower()
    for hint, arch in FILENAME_ARCH_HINTS:
        if hint in name:
            return arch
    return None


_compiler_list_cache: Optional[list] = None

def _fetch_compiler_list() -> list:
    global _compiler_list_cache
    if _compiler_list_cache is None:
        req = urllib.request.Request(
            f"{CE_BASE}/api/compilers/c",
            headers={"Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            _compiler_list_cache = json.loads(resp.read())
    return _compiler_list_cache


def resolve_compiler(arch: str, version: Optional[str]) -> tuple[str, str]:
    """Return (compiler_id, extra_flags) for the given arch + version.

    version: None / "trunk" → latest trunk
             "14", "18", "20" → latest release in that major version
    """
    if arch.upper() not in ARCH_COMPILER_MAP:
        raise ValueError(f"Unknown architecture: {arch}")
    trunk_id, versioned_prefix, extra_flags = ARCH_COMPILER_MAP[arch.upper()]

    if not version or version == "trunk":
        return trunk_id, extra_flags

    # Find the best matching versioned compiler from CE's live list
    compilers = _fetch_compiler_list()
    major = int(version)
    # CE IDs for major version N look like {prefix}{N}{minor}{patch}
    # e.g. armv8-cclang1810 for 18.1.0 → prefix="armv8-cclang", suffix starts with "18"
    candidates = [
        c["id"] for c in compilers
        if c["id"].startswith(versioned_prefix)
        and not c["id"].endswith("trunk")
    ]
    # Extract the numeric suffix and filter by major version
    def suffix_num(cid: str) -> int:
        suffix = cid[len(versioned_prefix):]
        try:
            return int(suffix)
        except ValueError:
            return -1

    matching = [cid for cid in candidates if str(major) == str(suffix_num(cid))[:len(str(major))]]
    if not matching:
        raise ValueError(
            f"No clang {version} found for arch {arch}. "
            f"Available: {sorted(candidates)[-5:]}"
        )
    # Pick the highest (latest patch) among matching
    best = max(matching, key=suffix_num)
    return best, extra_flags


def construct_flags(optimization: str, arch: Optional[str], version: Optional[str] = None) -> tuple[str, str]:
    """Return (compiler_id, flags_string).

    Optimization string format:
      O3                              → -O3
      O3--aarch64-stress-promote-const→ -O3 -mllvm --aarch64-stress-promote-const
      O0                              → -O0 -Xclang -disable-O0-optnone
      O2-fno-vectorize                → -O2 -fno-vectorize
      O3-flag1,-flag2,--mllvm-flag    → -O3 -flag1 -flag2 -mllvm --mllvm-flag
      --some-mllvm-flag               → -mllvm --some-mllvm-flag
    Flags starting with '--' automatically get '-mllvm' prepended.
    """
    compiler_id, arch_extra = resolve_compiler(arch or "X8664", version)
    result_flags = []
    if arch_extra:
        result_flags.append(arch_extra)

    parts = optimization.strip().split(',')
    first = parts[0]

    if first.startswith('O'):
        opt_parts = first.split('-', 1)
        opt_level = opt_parts[0]
        result_flags.append(f"-{opt_level}")
        if opt_level == "O0":
            result_flags.append("-Xclang -disable-O0-optnone")
        if len(opt_parts) > 1:
            flag = "-" + opt_parts[1]
            result_flags.append(f"-mllvm {flag}" if flag.startswith('--') else flag)
    else:
        result_flags.append(f"-mllvm {first}" if first.startswith('--') else first)

    for flag in parts[1:]:
        result_flags.append(f"-mllvm {flag}" if flag.startswith('--') else flag)

    return compiler_id, " ".join(result_flags)


def resolve_config(
    opt: str,
    arch: Optional[str],
    version: Optional[str],
    compiler_override: Optional[str],
) -> tuple[str, str]:
    """Return (compiler_id, flags) for one user-facing optimization string."""
    compiler_id, flags = construct_flags(opt, arch, version)
    if compiler_override:
        compiler_id = compiler_override
    return compiler_id, flags


def parse_metadata(source: str) -> dict:
    """Extract FLAG / Optimization / Reported-at / Source-line from header comments."""
    meta = {}
    for line in source.splitlines():
        stripped = line.strip().lstrip('/*').strip()
        if stripped.startswith('FLAG:'):
            meta['flag'] = stripped[5:].strip()
        elif stripped.startswith('Optimization:'):
            meta['optimizations'] = stripped[13:].strip().split('|')
        elif stripped.startswith('Reported at:'):
            meta['reported_at'] = stripped[12:].strip()
        elif stripped.startswith('Source line:'):
            meta['source_line'] = stripped[12:].strip()
    return meta


def _post(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors='replace')
        raise RuntimeError(f"HTTP {e.code}: {body[:300]}") from e


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors='replace')
        raise RuntimeError(f"HTTP {e.code}: {body[:300]}") from e


def fetch_shortlink_state(link: str) -> tuple[str, str, str, str, str]:
    """Resolve a godbolt shortlink id or URL to its stored source/compiler state."""
    link_id = link.rstrip('/').split('/')[-1].split('?')[0].split('#')[0]
    info = _get(f"{CE_BASE}/api/shortlinkinfo/{link_id}")
    sessions = info.get("sessions", [])
    if not sessions:
        raise RuntimeError(f"shortlink {link_id}: no sessions in state")
    sess = sessions[0]
    comps = sess.get("compilers", [])
    if not comps:
        raise RuntimeError(f"shortlink {link_id}: no compilers in state")
    comp = comps[0]
    return (sess.get("source", ""), comp.get("id", ""),
            comp.get("options", ""), sess.get("language", "c"), link_id)


def ce_compile(source: str, compiler_id: str, flags: str, lang: str = "c") -> dict:
    return _post(
        f"{CE_BASE}/api/compiler/{compiler_id}/compile",
        {
            "source": source,
            "options": {
                "userArguments": flags,
                "filters": {
                    "intel": False, "demangle": True, "labels": False,
                    "directives": True, "commentOnly": True, "trim": False,
                },
            },
            "lang": lang,
        },
    )


def _shortlink_compiler_entry(compiler_id: str, flags: str) -> dict:
    return {
        "id": compiler_id, "options": flags,
        "filters": {
            "intel": False, "demangle": True, "labels": False,
            "directives": True, "commentOnly": True, "trim": False,
        },
    }


def ce_shortlink_multi(source: str, compiler_configs: list[tuple[str, str]], lang: str = "c") -> str:
    result = _post(
        f"{CE_BASE}/api/shortener",
        {
            "sessions": [{
                "id": 1, "language": lang, "source": source,
                "compilers": [
                    _shortlink_compiler_entry(compiler_id, flags)
                    for compiler_id, flags in compiler_configs
                ],
            }]
        },
    )
    return result.get("url", "")


def ce_shortlink(source: str, compiler_id: str, flags: str, lang: str = "c") -> str:
    return ce_shortlink_multi(source, [(compiler_id, flags)], lang)


def _pick_opt(meta: dict, flag: Optional[str] = None) -> str:
    """Choose the best optimization string from metadata."""
    if 'optimizations' not in meta:
        return "O3"
    flag_name = (flag or meta.get('flag', '')).lstrip('-')
    if flag_name:
        matching = [o for o in meta['optimizations'] if flag_name in o]
        if matching:
            return matching[0]
    return meta['optimizations'][0]


def _compare_opts(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def compile_one(
    source: str,
    opt: str,
    arch: Optional[str],
    version: Optional[str],
    compiler_override: Optional[str],
    lang: str,
    shortlink_only: bool,
    asm_lines: int,
    shortlink_compilers: Optional[list[tuple[str, str]]] = None,
) -> dict:
    """Compile a single (source, opt, arch, version) combination. Returns result dict."""
    compiler_id, flags = resolve_config(opt, arch, version, compiler_override)

    print(f"Compiling  : {compiler_id}")
    print(f"Flags      : {flags}")

    try:
        result = ce_compile(source, compiler_id, flags, lang)
        shortlink = ce_shortlink_multi(
            source,
            shortlink_compilers or [(compiler_id, flags)],
            lang,
        )

        asm = [l.get('text', '') for l in result.get('asm', [])]
        stderr = [l.get('text', '') for l in result.get('stderr', [])]
        rc = result.get('code', -1)

        print(f"Return code: {rc}")
        print(f"Shortlink  : {shortlink}")
        print(f"ASM lines  : {len(asm)}")
        if stderr:
            print("Stderr:")
            for line in stderr[:5]:
                print(f"  {line}")
        if not shortlink_only and asm:
            print(f"Assembly (first {asm_lines} lines):")
            for line in asm[:asm_lines]:
                print(f"  {line}")

        return {
            "opt": opt, "compiler": compiler_id, "flags": flags,
            "shortlink": shortlink, "return_code": rc,
            "asm_line_count": len(asm), "asm": asm, "stderr": stderr,
        }
    except Exception as e:
        print(f"ERROR      : {e}", file=sys.stderr)
        return {"opt": opt, "compiler": compiler_id, "flags": flags, "error": str(e)}


def run_batch(batch_file: str, output_file: Optional[str], shortlink_only: bool, asm_lines: int) -> int:
    """Process a JSON batch file. Each entry produces one result dict."""
    with open(batch_file) as f:
        entries = json.load(f)

    all_results = []
    for i, entry in enumerate(entries):
        entry_id = entry.get("id", f"entry-{i}")
        print(f"\n=== {entry_id} ===")

        # Load source
        if "source_file" in entry:
            with open(entry["source_file"]) as f:
                source = f.read()
            filename = entry["source_file"]
        elif "source" in entry:
            source = entry["source"]
            filename = ""
        else:
            print("ERROR: entry missing 'source_file' or 'source'", file=sys.stderr)
            all_results.append({"id": entry_id, "error": "missing source"})
            continue

        if "reported_source_text" in entry:
            text = entry["reported_source_text"].strip()
            source = f"/* CT-violated expression: {text} */\n" + source

        meta = parse_metadata(source)

        # Resolve arch: explicit > flag inference > filename inference
        arch = entry.get("arch")
        if not arch and "flag" in entry:
            arch = infer_arch_from_flag(entry["flag"])
        if not arch:
            arch = infer_arch_from_filename(filename)

        # Resolve opt
        opt = entry.get("opt")
        if not opt:
            if 'optimizations' in meta:
                opt = _pick_opt(meta, entry.get("flag"))
            elif "flag" in entry:
                # Construct a basic opt from the flag alone
                flag = entry["flag"]
                opt = f"O3{flag}" if not flag.startswith('-') else f"O3-{flag.lstrip('-')}"
                # Normalize: O3--flag format
                opt = f"O3,{flag}" if flag.startswith('--') else f"O3{flag}"
            else:
                opt = "O3"

        result = compile_one(
            source=source,
            opt=opt,
            arch=arch,
            version=entry.get("version"),
            compiler_override=entry.get("compiler"),
            lang=entry.get("lang", "c"),
            shortlink_only=shortlink_only,
            asm_lines=asm_lines,
            shortlink_compilers=(
                [resolve_config(opt, arch, entry.get("version"), entry.get("compiler"))] + [
                    resolve_config(compare_opt, arch, entry.get("version"), entry.get("compiler"))
                    for compare_opt in _compare_opts(entry.get("compare_with"))
                ]
                if entry.get("compare_with") is not None else None
            ),
        )
        result["id"] = entry_id
        all_results.append(result)
        print()

    if output_file:
        with open(output_file, 'w') as f:
            json.dump(all_results, f, indent=2)
        print(f"Batch results saved to: {output_file}")
    else:
        print(json.dumps(all_results, indent=2))

    return 0


def run_from_link(link: str, output_file: Optional[str], shortlink_only: bool, asm_lines: int) -> int:
    """Audit an existing shortlink by fetching its state and recompiling it for asm."""
    source, compiler_id, flags, lang, link_id = fetch_shortlink_state(link)
    print(f"From link  : {link_id}")
    print(f"Compiler   : {compiler_id}")
    print(f"Flags      : {flags}")
    print(f"Source     : {len(source)} bytes")

    result = ce_compile(source, compiler_id, flags, lang)
    asm = [l.get('text', '') for l in result.get('asm', [])]
    stderr = [l.get('text', '') for l in result.get('stderr', [])]
    rc = result.get('code', -1)

    print(f"Return code: {rc}")
    print(f"ASM lines  : {len(asm)}")
    if stderr:
        print("Stderr:")
        for line in stderr[:5]:
            print(f"  {line}")
    if not shortlink_only and asm:
        print(f"Assembly (first {asm_lines} lines):")
        for line in asm[:asm_lines]:
            print(f"  {line}")

    out = {
        "from_link": link_id, "compiler": compiler_id, "flags": flags,
        "lang": lang, "source_bytes": len(source), "return_code": rc,
        "asm_line_count": len(asm), "asm": asm, "stderr": stderr, "source": source,
    }
    if output_file:
        with open(output_file, 'w') as f:
            json.dump(out, f, indent=2)
        print(f"Results saved to: {output_file}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compile C/C++ on Compiler Explorer and get shortlinks."
    )

    # Batch mode
    parser.add_argument("--batch", metavar="INPUT.JSON",
                        help="Process a JSON list of compile requests (batch mode)")

    # From-link mode
    parser.add_argument("--from-link", metavar="ID_OR_URL", dest="from_link",
                        help="Audit an existing godbolt shortlink: fetch its stored "
                             "source/compiler/flags and recompile to get the assembly")

    # Single-file mode
    parser.add_argument("source_file", nargs="?", help="Path to source file")
    parser.add_argument("--compiler", help="Override CE compiler ID directly")
    parser.add_argument(
        "--arch",
        help="Target arch: AARCH64, X8664, X8632, I686, ARM, RISCV, MIPS64, MIPS32, MIPS32EL",
    )
    parser.add_argument(
        "--version",
        help="Clang major version: 'trunk' (default) or e.g. '14', '18', '20'",
    )
    parser.add_argument(
        "--opt",
        help="Optimization string, e.g. O3--aarch64-stress-promote-const",
    )
    parser.add_argument(
        "--compare-with",
        action="append",
        help="Add another compiler pane to the generated shortlink using this optimization string",
    )
    parser.add_argument("--lang", default="c", choices=["c", "c++"])
    parser.add_argument("--output", help="Write JSON results to this file")
    parser.add_argument("--shortlink-only", action="store_true",
                        help="Skip assembly dump, only print shortlinks")
    parser.add_argument("--all-opts", action="store_true",
                        help="Compile every opt variant from file metadata")
    parser.add_argument("--asm-lines", type=int, default=20,
                        help="Assembly lines to show (default: 20)")
    args = parser.parse_args()

    # --- From-link mode ---
    if args.from_link:
        return run_from_link(args.from_link, args.output, args.shortlink_only, args.asm_lines)

    # --- Batch mode ---
    if args.batch:
        return run_batch(args.batch, args.output, args.shortlink_only, args.asm_lines)

    # --- Single-file mode ---
    if not args.source_file:
        parser.error("source_file is required (or use --batch)")

    with open(args.source_file) as f:
        source = f.read()

    meta = parse_metadata(source)
    if meta:
        print("Metadata:")
        if 'flag' in meta:
            print(f"  FLAG        : {meta['flag']}")
        if 'optimizations' in meta:
            print(f"  Opt variants: {len(meta['optimizations'])}")
        if 'reported_at' in meta:
            print(f"  Reported at : {meta['reported_at']}")
        if 'source_line' in meta:
            print(f"  Source line : {meta['source_line']}")
        print()

    arch = args.arch
    if arch is None:
        arch = infer_arch_from_filename(args.source_file)
        if arch is None and 'flag' in meta:
            arch = infer_arch_from_flag(meta['flag'])

    configs: list[tuple[str, str, str, str]] = []  # (opt, arch, version, compiler_override)

    if args.all_opts and 'optimizations' in meta:
        for opt in meta['optimizations']:
            configs.append((opt, arch, args.version, args.compiler))
    else:
        opt = args.opt or _pick_opt(meta)
        configs.append((opt, arch, args.version, args.compiler))

    results = []
    for opt, a, ver, comp_override in configs:
        shortlink_compilers = None
        if args.compare_with:
            shortlink_compilers = [resolve_config(opt, a, ver, comp_override)]
            shortlink_compilers.extend(
                resolve_config(compare_opt, a, ver, comp_override)
                for compare_opt in args.compare_with
            )

        result = compile_one(
            source=source, opt=opt, arch=a, version=ver,
            compiler_override=comp_override,
            lang=args.lang, shortlink_only=args.shortlink_only,
            asm_lines=args.asm_lines,
            shortlink_compilers=shortlink_compilers,
        )
        result["opt"] = opt
        results.append(result)
        print()

    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"Results saved to: {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
