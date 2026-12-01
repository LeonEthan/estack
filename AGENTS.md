# estack

Personal fork of `t3dotgg/tstack` (`upstream`). Keep changes lean and easy to merge from upstream.

- Each skill lives in `skills/<name>/SKILL.md` with YAML frontmatter `name` matching the folder name and optional `agents/openai.yaml` metadata.
- When adapting an upstream skill, prefer adding a short top `## Config override` block rather than rewriting the body, so `git merge upstream/main` stays clean.
- User overrides live in a single file: `${ESTACK_CONFIG:-~/.config/estack/config.md}` (read on demand by skills; never auto-injected into global rules).
- Portable cross-provider review execution outside T3 Code lives in `skills/setup-estack/scripts/estack-runner` (Python 3.9+ stdlib only). Keep CLI dialect details in the script, not duplicated across `SKILL.md` files.
- Keep instructions concise to guard the context window.
- Sync locally via `./scripts/install.sh` (symlinks into `~/.claude/skills`, `~/.agents/skills`, and detected `~/.codex/skills`, `~/.config/opencode/skills`, `~/.pi/agent/skills`, `~/.gemini/config/skills`).
- Before committing, run: `python3 scripts/check.py` (compiles scripts, validates frontmatter/metadata/portability, and runs unit tests).
