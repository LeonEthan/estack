#!/usr/bin/env python3
"""Pre-commit verification suite for estack.

Checks:
  1. Python syntax compilation (`py_compile`) of all Python scripts.
  2. Every `skills/<name>/SKILL.md` has valid frontmatter with `name == <name>`
     and non-empty `description`.
  3. Every `skills/<name>/agents/openai.yaml` has required interface keys.
  4. Relative markdown/script references inside `SKILL.md` resolve to real files.
  5. Portability lint: every skill mentioning T3 Code-only tools must also
     provide a non-T3 execution path (no unguarded T3-only lock-in).
  6. Runs `tests/test_estack.py` via unittest.
"""

from __future__ import annotations

import py_compile
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"

PYTHON_SCRIPTS = [
    SKILLS_DIR / "babysit-pr" / "scripts" / "pr-wait",
    SKILLS_DIR / "setup-estack" / "scripts" / "estack-runner",
    REPO_ROOT / "scripts" / "check.py",
    REPO_ROOT / "tests" / "test_estack.py",
]

T3_ONLY_TOOLS = (
    "orchestrator_capabilities",
    "delegate_task",
    "watch_pull_request",
    "unwatch_pull_request",
    "t3_thread_send",
    "t3_thread_launch",
    "create_threads",
)

NON_T3_MARKERS = (
    "estack-runner",
    "pr-wait",
    "Outside T3",
    "Everywhere else",
    "Elsewhere",
    "In T3 Code",
)


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening '---' YAML frontmatter")
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        raise ValueError("missing closing '---' YAML frontmatter")
    fields: dict[str, str] = {}
    current_key = None
    for line in lines[1:end_idx]:
        if re.match(r"^[a-zA-Z0-9_-]+:", line):
            k, v = line.split(":", 1)
            current_key = k.strip()
            fields[current_key] = v.strip()
        elif current_key and (line.startswith(" ") or line.startswith("\t")):
            fields[current_key] = (fields[current_key] + " " + line.strip()).strip()
    return fields


def check_py_compile(errors: list[str]) -> None:
    for script in PYTHON_SCRIPTS:
        if not script.exists():
            errors.append(f"missing python script: {script.relative_to(REPO_ROOT)}")
            continue
        try:
            py_compile.compile(str(script), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"py_compile failed for {script.relative_to(REPO_ROOT)}: {exc}")


def check_skills(errors: list[str]) -> None:
    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("no skill directories found under skills/")
        return

    for sdir in skill_dirs:
        skill_md = sdir / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"{sdir.relative_to(REPO_ROOT)}: missing SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8")
        try:
            fm = parse_frontmatter(text)
        except ValueError as exc:
            errors.append(f"{skill_md.relative_to(REPO_ROOT)}: {exc}")
            continue

        if fm.get("name") != sdir.name:
            errors.append(
                f"{skill_md.relative_to(REPO_ROOT)}: frontmatter name '{fm.get('name')}' != directory '{sdir.name}'"
            )
        if not fm.get("description") or fm.get("description") in (">-", "|"):
            errors.append(f"{skill_md.relative_to(REPO_ROOT)}: empty description")

        for m in re.finditer(r"\[[^\]]+\]\((\.\./[^)]+|scripts/[^)]+)\)", text):
            rel = m.group(1)
            target = (sdir / rel).resolve()
            if not target.exists():
                errors.append(f"{skill_md.relative_to(REPO_ROOT)}: broken relative link '{rel}'")

        for m in re.finditer(r"`((?:\.\./[a-z0-9-]+/)?scripts/[a-zA-Z0-9._-]+)", text):
            rel = m.group(1)
            target = (sdir / rel).resolve()
            if not target.exists():
                errors.append(f"{skill_md.relative_to(REPO_ROOT)}: broken script ref '{rel}'")

        normalized_text = re.sub(r"\s+", " ", text)
        mentioned_t3 = [t for t in T3_ONLY_TOOLS if t in normalized_text]
        if mentioned_t3:
            if not any(marker in normalized_text for marker in NON_T3_MARKERS):
                errors.append(
                    f"{skill_md.relative_to(REPO_ROOT)}: mentions T3-only tool(s) {mentioned_t3} without a non-T3 fallback or T3 guard"
                )

        openai_yaml = sdir / "agents" / "openai.yaml"
        if not openai_yaml.exists():
            errors.append(f"{sdir.relative_to(REPO_ROOT)}: missing agents/openai.yaml")
        else:
            yaml_txt = openai_yaml.read_text(encoding="utf-8")
            for req_key in ("interface:", "display_name:", "short_description:", "default_prompt:"):
                if req_key not in yaml_txt:
                    errors.append(f"{openai_yaml.relative_to(REPO_ROOT)}: missing '{req_key}'")


def check_unit_tests(errors: list[str]) -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(REPO_ROOT / "tests"), "-v"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        errors.append("unit tests failed:\n" + proc.stdout + proc.stderr)
    else:
        print(proc.stderr.strip() or proc.stdout.strip())


def main() -> int:
    errors: list[str] = []
    check_py_compile(errors)
    check_skills(errors)
    check_unit_tests(errors)
    if errors:
        print("FAILED checks:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
