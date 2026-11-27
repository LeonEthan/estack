# estack

Personal fork of `t3dotgg/tstack` (`upstream`). Keep changes lean and easy to merge from upstream.

- Each skill lives in `skills/<name>/SKILL.md` with YAML frontmatter `name` matching the folder name.
- When adapting an upstream skill, prefer adding a short top `## Config override` block rather than rewriting the body, so `git merge upstream/main` stays clean.
- User overrides live in a single file: `${ESTACK_CONFIG:-~/.config/estack/config.md}` (read on demand by skills; never auto-injected into global rules).
- Keep instructions concise to guard the context window.
- Sync locally via `./scripts/install.sh` (symlinks into `~/.claude/skills`, `~/.agents/skills`, and `~/.gemini/config/skills` when present).
- Before committing, run: `python3 -m py_compile skills/babysit-pr/scripts/pr-wait` and verify every `SKILL.md` frontmatter `name` matches its directory.
