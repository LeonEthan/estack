---
name: setup-estack
description: Configure which models and gating bots estack uses. Detects available providers and writes ~/.config/estack/config.md so different provider subscriptions work out of the box. Use for /setup-estack, "setup estack", "configure estack", or changing estack models.
---

# Setup estack

Write estack's user configuration to a single file:

`${ESTACK_CONFIG:-~/.config/estack/config.md}`

Do not write copies into `~/.claude/rules/` or `~/.cursor/rules/`. Estack skills
read this file on demand, so unrelated sessions pay zero context cost and all
harnesses stay in sync.

## Config format

Store **intent** (`provider / latest Family / effort`) instead of brittle
versioned slugs or provider-specific option names. Only use `pin: <model-id>`
when the user explicitly wants to lock an exact version.

```markdown
# estack configuration
# schema: 1
# Delete any line to fall back to the skill default.
# Format: <provider> / <latest Family | pin: model-id> / <effort>
# Supported alias for reviewer: inherit-parent

reviewer: openai / latest Sol / high
council: anthropic / latest Opus / high; google / latest Gemini Neon / high; openai / latest Sol / high
gating_bots: none
```

## Steps

### 1. Detect available providers and models

- **In T3 Code:** call `orchestrator_capabilities`. List enabled providers where
  `canRunChildTask` is true, along with their available model families and
  supported effort values (`effort`, `reasoningEffort`, `thought_level`, or
  `thinking`).
- **Outside T3 Code:** enumerate the models your harness can pass to a subagent,
  or ask the user which providers and models they have access to.

Never write a provider, family, or pinned model ID you have not confirmed is
available. `inherit-parent` is always valid for `reviewer`.

### 2. Load current state

If `${ESTACK_CONFIG:-~/.config/estack/config.md}` already exists, read it and
treat its values as the current selections.

### 3. Ask and confirm

Prefer your harness's structured-question tool (`AskUserQuestion`,
`request_user_input`, `ask_question`) over free text. Configure these three
fields:

1. **`reviewer`** (used by `sol-loop`, `full-send`, and `full-stop`):
   - Offer the strongest detected model families at `high` effort (defaulting to
     `openai / latest Sol / high` when available), plus `inherit-parent` (runs
     on the parent chat model).
   - Note that if the configured reviewer is unavailable at runtime, the skill
     blocks and reports rather than silently downgrading.

2. **`council`** (used by `council`):
   - If 3 or more distinct enabled providers are detected, recommend 1 flagship
     model from each at `high` effort (for example `anthropic / latest Opus / high`,
     `google / latest Gemini Neon / high`, `openai / latest Sol / high`).
   - If only 1 or 2 providers are detected, let the user explicitly pick a
     2-provider or multi-family list (and optionally mark a seat
     `(non-blocking)`). Note that `council` will disclose the actual provider
     count in its PR review table instead of claiming a 3-provider council.

3. **`gating_bots`** (optional, used by `babysit-pr` when running `pr-wait`):
   - Default to `none` unless the user's repos require review bots such as
     `greptile, macroscope`.
   - Note that multiple bots use **OR** semantics (any one reviewing the head
     satisfies `--until ready`), and this setting applies to `pr-wait` only (T3
     Code's `watch_pull_request` does not track gating bots).

### 4. Validate and write

- Every configured provider/family (or `pin: <model-id>`) must match the
  detected set (`inherit-parent` always passes for `reviewer`).
- Every entry in `gating_bots` (unless `none`) must match `^[a-z0-9][a-z0-9-]{3,}$`
  and must not match a status bot (`github-actions`, `vercel`, `netlify`,
  `railway`, `cloudflare`).
- Create the parent directory if needed and overwrite the whole file cleanly so
  re-runs are idempotent.

### 5. Report

Report the exact file path written and the active selections. Remind the user:
- Changes take effect immediately on the next skill run (no session restart
  needed).
- In T3 Code, delegated child tasks do not re-read this file; the parent thread
  resolves models and options once and passes them explicitly.
- Re-run `/setup-estack` or edit/delete lines in the file at any time.
