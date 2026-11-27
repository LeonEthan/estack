---
name: council
description: Trigger this if the user says 'council'.
---

# Council

## Config override

If `${ESTACK_CONFIG:-~/.config/estack/config.md}` exists, read it first. If it
defines `council`, use its member list (respecting any `(non-blocking)` marker)
instead of the default 3-provider selection below:

- Resolve each `<provider> / latest <Family> / <effort>` (or `pin: <model-id>`)
  via `orchestrator_capabilities` in T3 Code, mapping `<effort>` to the model's
  actual option key (`effort`, `reasoningEffort`, `thought_level`, or
  `thinking`) and clamping to the closest supported value at or below the
  target.
- If a configured member is unavailable, report it instead of substituting.
- If the configured list spans fewer than 3 distinct providers, run the
  configured list as-is and disclose the actual count in the PR review section
  (add `Providers: <N>` under `Rounds:`) rather than presenting it as a
  3-provider council.
- Delegated child tasks do not read this config file; the parent resolves each
  member and passes it explicitly.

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
