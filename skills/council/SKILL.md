---
name: council
description: Trigger this if the user says 'council'.
---

# Council

## Config override

If `${ESTACK_CONFIG:-~/.config/estack/config.md}` exists, read it first. If it
defines `council`, use its member list (respecting any `(non-blocking)` marker
and optional `<backend>:` prefix) instead of the default 3-provider selection:

- **In T3 Code** (for seats without a local CLI prefix): resolve via
  `orchestrator_capabilities`, map `<effort>` to the model's option key
  (`effort`, `reasoningEffort`, `thought_level`, or `thinking`) clamped at or
  below target, and launch `delegate_task` in parallel. Delegated children do
  not read `config.md`; pass resolved targets explicitly.
- **Outside T3 Code** (or for seats prefixed `codex:`, `claude:`, `pi:`,
  `opencode:`): run `../setup-estack/scripts/estack-runner run --role council --repo <abs-path> --prompt-file <file> --json`
  (absolute path from the installed `setup-estack` skill). Use native read-only
  subagents only for `native:` seats.
- If a configured blocking member is unavailable, report it and stop. Never
  silently substitute. If the configured list spans fewer than 3 distinct
  providers, run it as-is and disclose `Providers: <N>` under `Rounds:` in the
  PR review table.

Before an audit, address outstanding PR comments, fix known issues, and run
relevant checks. Give council the updated implementation; do not defer known
fixes until reviews return. If the user wants to discard the implementation
and explore new ideas, skip fixes to code being replaced.

Bring in three delegates to help with the user's request, usually for review
or feedback. Use one strong model from each of three different providers, at
high reasoning effort. If the user's instructions name council members, use
those. Otherwise pick the latest flagship model from each provider, for
example Claude Opus, GPT Sol, and Gemini Neon.

In T3 Code, use `orchestrator_capabilities` to resolve the models, then
`delegate_task` to start one delegate per model in parallel. Elsewhere, use
the harness's subagent tools. If you cannot reach three providers, or a named
member is unavailable, report it instead of substituting.

Give each delegate the request and relevant context. For review or feedback,
keep their work read-only. Collect their responses and summarize the useful
findings, disagreements, and recommended next steps.

Do not wait idle. When a result arrives, check its findings against the code
at once and decide what to fix while the other delegates run. Do not edit
files while a delegate still reviews the same checkout. If the user's
instructions mark a delegate as non-blocking, do not wait for it; treat a
late result as feedback and do not record its score.

For a code review, ask each delegate for a score out of 10.
Count each full review pass as one round.
A fresh review after fixes starts a new round.

If the work ends in a pull request, put the results in the PR description.
Put this section before the model and harness line at the end:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | 7/10 | 9/10 |
| GPT Sol | 8/10 | 10/10 |
| Gemini Neon | 7/10 | 9/10 |
```

If a delegate gives no score, write `no score`. Do not invent one.
If the PR is open, edit the description. Do not post a comment for this.
If there is no PR, put the same results in the final reply only.

If you agree with their recommendations, make the changes and request a fresh
review after. Continue this process until all delegates are satisfied with the
outcome.

Do not let repeated reviews result in scope creep. It is your job to fight to
keep scope limited.
