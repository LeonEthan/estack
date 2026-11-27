# estack

Personal, iteratively maintained agent skills pack forked from
[t3dotgg/tstack](https://github.com/t3dotgg/tstack). Works in Claude Code,
Codex, and [T3 Code](https://github.com/pingdotgg/t3code), using T3 Code
features when available and falling back to native tools otherwise.

## Skills

| Skill | Say | What it does |
|---|---|---|
| `setup-estack` | `/setup-estack`, "setup estack" | Detects your available providers/models and writes `~/.config/estack/config.md`. |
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

## Install & Sync

```bash
git clone https://github.com/LeonEthan/estack
cd estack
./scripts/install.sh
```

By default, `scripts/install.sh` symlinks every skill into `~/.claude/skills`,
`~/.agents/skills`, and (when present) `~/.gemini/config/skills` for
Antigravity, so edits in this repo take effect immediately. It refuses to
overwrite non-estack files/directories and cleans stale symlinks owned by this
repo. Pass custom target directories as arguments to override:

```bash
./scripts/install.sh ~/.claude/skills ~/.codex/skills
```

## Configure for your subscriptions

Run `/setup-estack` (or create `~/.config/estack/config.md`, overridable via
`$ESTACK_CONFIG`) to map `reviewer`, `council`, and optional `gating_bots` to
the providers you actually subscribe to:

```markdown
# estack configuration
# schema: 1

reviewer: openai / latest Sol / high
council: anthropic / latest Opus / high; google / latest Gemini Neon / high; openai / latest Sol / high
gating_bots: none
```

Skills read this file on demand and fall back to built-in defaults if absent.

## Requirements

- An authenticated [GitHub CLI](https://cli.github.com) (`gh`).
- `python3` for `babysit-pr`'s `pr-wait` script.
- `council` and `sol-loop` use cross-provider subagents when configured
  (`delegate_task` in T3 Code, or your harness's subagent support).

## Upstream & License

Forked from [t3dotgg/tstack](https://github.com/t3dotgg/tstack). Sync selective
upstream updates via:

```bash
git fetch upstream
git log --oneline HEAD..upstream/main
```

[MIT](LICENSE)
