#!/usr/bin/env python3
"""Install the skills declared in skills.json as symlinks in each agent's skill directory.

Local skills link to their source in this repo. Remote skills are fetched at the
pinned commit into ~/.cache/agent-skills and linked from there. A skill marked
"manual" gets each client's switch for "only when invoked by name".

Removing a skill from skills.json (or an agent from its "to" list) removes the
symlink on the next run. Real directories and foreign symlinks are never touched.

Usage: sync-skills.py [--dry-run]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "skills.json"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "agent-skills"
DRY = "--dry-run" in sys.argv


def log(msg):
    print(("[dry-run] " if DRY else "") + msg)


def expand(path):
    path = re.sub(r"\$\{(\w+):-([^}]*)\}", lambda m: os.environ.get(m.group(1)) or m.group(2), path)
    return Path(os.path.expanduser(os.path.expandvars(path)))


def fetch(name, spec):
    dest = CACHE / f"{name}@{spec['rev'][:12]}"
    if (dest / "SKILL.md").is_file():
        return dest
    log(f"fetch {spec['src']}//{spec['path']}@{spec['rev'][:12]}")
    if DRY:
        return dest
    with tempfile.TemporaryDirectory() as tmp:
        git = ["git", "-C", tmp]
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run(git + ["remote", "add", "origin", spec["src"]], check=True)
        subprocess.run(git + ["sparse-checkout", "set", "--no-cone", f"/{spec['path']}/"], check=True)
        subprocess.run(git + ["fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", spec["rev"]], check=True)
        subprocess.run(git + ["checkout", "-q", "FETCH_HEAD"], check=True)
        src = Path(tmp) / spec["path"]
        if not (src / "SKILL.md").is_file():
            sys.exit(f"{name}: no SKILL.md at {spec['path']}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git"))
    return dest


def set_frontmatter(skill_md, key, value):
    text = skill_md.read_text()
    head, sep, body = text[4:].partition("\n---")
    if not text.startswith("---\n") or not sep:
        sys.exit(f"{skill_md}: missing frontmatter")
    line = f"{key}: {value}"
    pattern = re.compile(rf"^{re.escape(key)}:.*$", re.M)
    if pattern.search(head):
        new_head = pattern.sub(line, head, count=1)
    else:
        new_head = head + "\n" + line
    if new_head != head:
        log(f"{skill_md}: set {line}")
        if not DRY:
            skill_md.write_text("---\n" + new_head + sep + body)


def make_manual(skill_dir):
    # Claude Code: hide the description from the model; /name still works.
    set_frontmatter(skill_dir / "SKILL.md", "disable-model-invocation", "true")
    # Codex: no implicit invocation; $name still works.
    yaml = skill_dir / "agents" / "openai.yaml"
    text = yaml.read_text() if yaml.is_file() else ""
    if "allow_implicit_invocation" not in text:
        log(f"{yaml}: set policy.allow_implicit_invocation false")
        if not DRY:
            yaml.parent.mkdir(exist_ok=True)
            if text and not text.endswith("\n"):
                text += "\n"
            yaml.write_text(text + "policy:\n  allow_implicit_invocation: false\n")


def managed(link):
    """A symlink we created: it points at this repo's skills or the cache."""
    if not link.is_symlink():
        return False
    target = Path(os.path.realpath(link))
    return any(root in target.parents for root in (HERE.resolve(), CACHE.resolve()))


def main():
    manifest = json.loads(MANIFEST.read_text())
    targets = {key: expand(path) for key, path in manifest["targets"].items()}
    wanted = {key: {} for key in targets}

    for name, spec in manifest["skills"].items():
        unknown = set(spec["to"]) - set(targets)
        if unknown:
            sys.exit(f"{name}: unknown target(s) {sorted(unknown)}")
        if "rev" in spec:
            source = fetch(name, spec)
            if not DRY:
                set_frontmatter(source / "SKILL.md", "name", name)
        else:
            source = HERE / spec["src"]
        if spec.get("manual") and source.exists():
            make_manual(source)
        for key in spec["to"]:
            wanted[key][name] = source

    for key, root in targets.items():
        if not DRY:
            root.mkdir(parents=True, exist_ok=True)
        existing = {p.name: p for p in root.iterdir()} if root.is_dir() else {}
        for name, source in wanted[key].items():
            link = root / name
            if link.is_symlink() and Path(os.readlink(link)) == source:
                continue
            if link.exists() and not managed(link):
                print(f"skip {link}: exists and is not managed by this script")
                continue
            log(f"link {link} -> {source}")
            if not DRY:
                if link.is_symlink():
                    link.unlink()
                link.symlink_to(source)
        for name, path in existing.items():
            if name not in wanted[key] and managed(path):
                log(f"unlink {path}")
                if not DRY:
                    path.unlink()


if __name__ == "__main__":
    main()
