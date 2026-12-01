# estack

Personal, iteratively maintained agent skills pack forked from
[t3dotgg/tstack](https://github.com/t3dotgg/tstack). Works in
Claude Code, Codex CLI, OpenCode, Pi, Antigravity, any Agent Skills client,
and [T3 Code](https://github.com/pingdotgg/t3code). Uses T3 Code
native features when running inside T3 Code and routes cross-provider reviews
through local authenticated CLIs (`skills/setup-estack/scripts/estack-runner`)
everywhere else.

## Skills

| Skill | Say | What it does |
|---|---|---|
| `setup-estack` | `/setup-estack`, `$setup-estack`, "setup estack" | Detects authenticated local CLIs and host capabilities, then writes `~/.config/estack/config.md`. |
| `full-send` | "full send" | Takes a change to a merged PR with nobody watching: proves it, reviews it, files it, babysits it, merges it. |
| `full-stop` | "full stop" | Same as `full-send`, but stops when the PR is ready for you to merge. |
| `council` | "council" | Gets review from multiple providers' flagship models (default 3, configurable), and loops until they agree. |
| `sol-loop` | "sol loop", "review loop" | Reviews a change with your configured reviewer (default GPT Sol) in a loop until both agents agree. |
| `file-pr` | "file a PR" | Files a short PR that leads with the problem, not an inventory of changes. |
| `takeover` | "take over" | Finishes someone else's PR, branch, or agent thread, and keeps their credit. |
| `babysit-pr` | "babysit" | Watches a PR through CI and review bots, and fixes the real findings. |
| `modernize` | "modernize" | Rebases an old PR and decides if it should still exist. |
| `leaving-pr-comments` | (automatic) | Formats comments that an agent posts on your behalf. |

Some skills call others (`install.sh` links all of them together):

- `full-send` uses `sol-loop`, `file-pr`, and `babysit-pr`.
- `full-stop` uses `full-send`.
- `takeover` uses `modernize`, `file-pr`, `babysit-pr`, and `leaving-pr-comments`.
- `file-pr`, `babysit-pr`, and `modernize` use `leaving-pr-comments`.
- `sol-loop` and `council` use `setup-estack/scripts/estack-runner` for portable CLI execution outside T3 Code.

## Install & Sync

```bash
git clone https://github.com/LeonEthan/estack
cd estack
./scripts/install.sh
```

By default, `scripts/install.sh` symlinks every skill into `~/.claude/skills`
and `~/.agents/skills`, plus each detected harness directory on your machine
(`~/.codex/skills`, `~/.config/opencode/skills`, `~/.pi/agent/skills`,
`~/.gemini/config/skills`), so edits in this repo take effect immediately. It
refuses to overwrite non-estack files/directories and cleans stale symlinks
owned by this repo. Pass `--dry-run` to preview or custom target directories to
override:

```bash
./scripts/install.sh ~/.claude/skills ~/.codex/skills
```

## Configure for your subscriptions

Run `/setup-estack` (or `$setup-estack`, or create `~/.config/estack/config.md`,
overridable via `$ESTACK_CONFIG`) to map `reviewer`, `council`, and optional
`gating_bots` to the backends and providers you actually have. Supports
`schema: 2` (optional `<backend>:` prefix: `auto`, `t3`, `codex`, `claude`,
`pi`, `opencode`, `native`) and remains backward-compatible with `schema: 1`:

```markdown
# estack configuration
# schema: 2
# Format: [backend:] <provider> / <latest Family | pin: model-id> / <effort> [(non-blocking)]

reviewer: openai / latest Sol / high
council: anthropic / latest Opus / high; openai / latest Sol / high; pi / latest Kimi Pro / high
gating_bots: none
```

Check local CLI detection and config resolution anytime:

```bash
./skills/setup-estack/scripts/estack-runner detect
./skills/setup-estack/scripts/estack-runner validate --mode cli
```

Skills read this file on demand and fall back to built-in defaults if absent.

## Requirements

- An authenticated [GitHub CLI](https://cli.github.com) (`gh`).
- `python3` (3.9+, stdlib only) for `babysit-pr`'s `pr-wait`, `setup-estack`'s
  `estack-runner`, and `scripts/check.py`.
- Cross-provider reviews (`council` / `sol-loop`) use T3 Code `delegate_task`
  inside T3 Code, and `estack-runner` with authenticated local CLIs (`claude`,
  `codex`, `pi`, `opencode`) or native subagents (`inherit-parent`) elsewhere.

## Verify & Upstream

Run the repo checks before committing:

```bash
python3 scripts/check.py
```

Forked from [t3dotgg/tstack](https://github.com/t3dotgg/tstack). Sync selective
upstream updates via:

```bash
git fetch upstream
git log --oneline HEAD..upstream/main
```

[MIT](LICENSE)
