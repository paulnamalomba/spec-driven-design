---
name: base

description: Trigger this if the user says 'multi-opinion'.
---

# Multi Opinion (Council)

## When to Apply

When a user desires deep research about a bug, feature or review of a diff or an entire branch.

## Core Mindset: Seamless Coordination

Before an audit, address outstanding PR comments, fix known issues, and run relevant checks. Give council the updated implementation; do not defer known fixes until reviews return. If the user wants to discard the implementation and explore new ideas, skip fixes to code being replaced.

## Best Practices

Bring in delegates to help with the user's request, usually for research, review or feedback, via the following matrix (at most 1 Claude and 1 Gemini and 1 Gpt at once - all 3 for research; single gpt for a normal review or decision, 2 (gemini and gpt) for a big or risky review - big is diff >= 3000 lines):
- 1 Claude Opus 5.5 (Medium):
- 1 Gemini 4 Hydrogen (Medium):
  - via `/antigravity:research` or `$antigravity:research` for research tasks 
  - via `/antigravity:handoff` or `$antigravity:handoff` for implementation, analysis and review
- 1 GPT 6.2 Sol (Medium):

Use `/chief-of-staff` to resolve delegate models and start each delegate model in parallel. Use the harness's subagent tools warpped in that skil. If you cannot reach three providers, or a named member is unavailable, report it instead of substituting.

If the user's instructions name council members, use those. Otherwise pick the aforementioned models.

Give each delegate the request and relevant context. For review or feedback, keep their work read-only. Collect their responses and summarize the useful findings, disagreements, and recommended next steps.

Do not wait idle. When a result arrives, check its findings against the code at once and decide what to fix while the other delegates run. Do not edit files while a delegate still reviews the same checkout. If the user's instructions mark a delegate as non-blocking, do not wait for it; treat a late result as feedback and do not record its score.

For a code review, ask each delegate for a score out of 10. Count each full review pass as one round - a maximum of only 2 roudns are required and only 2 rounds when the first round does not achieve a score >= 9/10. A fresh review after fixes starts a new round if not.

If the work ends in a pull request, put the results in PR comments, each one in it's own comment in the PR (never the PR description):

```markdown
## Council review · Round <xx>

**<model> · <score out of 10>** · <commit hash>

**Changes requested:** <changes in bullet points below> or **Approved**: <approval message same line> or Mixed
```

## More Rules

- If a delegate gives no score, write `no score`. Do not invent one. 
- Whether or not the PR is open or any other state. Strictly post a comment for this as prescribed above in BEst Practices.
- If you agree with their recommendations, make the changes and request a fresh review after. Continue this process until all delegates are satisfied with the outcome.
- Do not let repeated reviews result in scope creep. It is your job to fight to keep scope limited.