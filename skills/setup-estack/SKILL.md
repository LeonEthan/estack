---
name: setup-estack
description: Configure which models, backends, and gating bots estack uses across harnesses. Detects authenticated local CLIs (claude, codex, pi, opencode) and host capabilities, then writes ~/.config/estack/config.md. Use for /setup-estack, $setup-estack, "setup estack", "configure estack", or changing estack models.
---

# Setup estack

Write estack's user configuration to a single portable file:

`${ESTACK_CONFIG:-~/.config/estack/config.md}`

Do not write copies into `~/.claude/rules/` or `~/.cursor/rules/`. Estack skills
read this file on demand so unrelated sessions pay zero context cost and all
harnesses share one source of truth.

## Config format (`schema: 2`, backward-compatible with `schema: 1`)

Store **intent** with an optional `<backend>:` prefix (`auto`, `t3`, `codex`,
`claude`, `pi`, `opencode`, `native`). Omit `<backend>:` to route automatically
(T3 Code uses `orchestrator_capabilities` when available; other harnesses route
through `scripts/estack-runner` to authenticated local CLIs). Use `pin: <model-id>`
when locking an exact version.

```markdown
# estack configuration
# schema: 2
# Delete any line to fall back to the skill default.
# Format: [backend:] <provider> / <latest Family | pin: model-id> / <effort> [(non-blocking)]
# Supported alias for reviewer: inherit-parent

reviewer: openai / latest Sol / high
council: anthropic / latest Opus / high; openai / latest Sol / high; pi / latest Kimi Pro / high
gating_bots: none
```

## Steps

### 1. Detect available backends and models

Run `scripts/estack-runner detect --json` from this skill's directory (use its
absolute path). It checks installed and authenticated local CLIs (`claude`,
`codex`, `pi`, `opencode`) plus `gh` auth.

- **In T3 Code:** also call `orchestrator_capabilities` and merge enabled
  providers where `canRunChildTask` is true. Note which providers exist only in
  T3 Code vs also via local CLIs.
- **Outside T3 Code:** rely on `estack-runner detect --json` plus your harness's
  native subagent capability (`inherit-parent`). Do not assume an installed CLI
  works unless `authenticated` is true (note `opencode` keys are not verified
  offline; only pick `opencode:` after confirming credentials work).

Never write a provider, backend, family, or pinned model ID you have not
confirmed is available. `inherit-parent` is always valid for `reviewer`.

### 2. Load current state

If `${ESTACK_CONFIG:-~/.config/estack/config.md}` already exists, read it and
treat its values as the current selections.

### 3. Ask and confirm

Prefer your harness's structured-question tool (`AskUserQuestion`,
`request_user_input`, `ask_question`) over free text. Configure these three
fields:

1. **`reviewer`** (used by `sol-loop`, `full-send`, and `full-stop`):
   - Offer the strongest detected model/backend at `high` effort (defaulting to
     `openai / latest Sol / high` when resolvable, or `codex: openai / latest default / high`),
     plus `inherit-parent` (runs a read-only native subagent on the parent chat model).
   - Remind the user that if the configured reviewer is unavailable at runtime,
     the skill blocks and reports rather than silently downgrading.

2. **`council`** (used by `council`):
   - If 3 or more distinct authenticated providers are available, recommend 1
     strong model from each at `high` effort.
   - If only 1 or 2 providers are available (or portable CLI seats differ from
     T3-only seats), let the user explicitly pick their seats and optionally
     mark any T3-only or slower seat `(non-blocking)`. `council` discloses the
     actual provider count (`Providers: <N>`) instead of claiming a 3-provider
     council.

3. **`gating_bots`** (optional, used by `babysit-pr` and `pr-wait`):
   - Default to `none` unless the user's repos require review bots such as
     `greptile, macroscope`.
   - Multiple bots use **OR** semantics (any one reviewing the head satisfies
     `--until ready`). `pr-wait` reads this field automatically when
     `--gating-bots` is omitted; in T3 Code, `babysit-pr` checks these bots
     explicitly alongside `watch_pull_request`.

### 4. Write and validate

- Create the parent directory if needed and overwrite the whole file cleanly so
  re-runs are idempotent.
- Run `scripts/estack-runner validate --mode <t3|cli> --json` (`--mode t3` inside
  T3 Code, `--mode cli` elsewhere) to verify syntax, `gating_bots` rules, and
  resolvability. Fix any validation errors before finishing.

### 5. Report

Report the exact file path written, active selections, and whether each seat
resolves in local CLI mode as well as T3 Code (if applicable). Remind the user:
- Changes take effect immediately on the next skill run.
- Re-run `/setup-estack` (or `$setup-estack`) or edit/delete lines anytime.
