**Use one council, one voice**

This skill owns the wording and placement of Paul's review. Use the selected multi-opinion skill for independent analysis. Load its current SKILL.md through the available skills catalog. The source entries in the skills repository are under `my-plugins/multi-opinion/skills/`.

- Default to `$multi-opinion:base` (`base/SKILL.md`) for the standard council.
- Select `$multi-opinion:codex` (`codex/SKILL.md`) for a Codex-only request.
- Select `$multi-opinion:gemini` (`gemini/SKILL.md`) for a Gemini-only request.

Use the requested variant once. Follow the active instructions and the chosen variant's rules for model selection, effort, size, risk, scoring and rounds. Do not hard-code model versions here. If delegation is disallowed, a required provider is unavailable or the plugin is missing, disclose that privately. Continue the direct review where possible. Never claim a council result, substitute a reviewer silently or assume an unavailable required review passed.

**Give reviewers the same evidence**

Supply the issue, scope, base and head SHAs, related merges, checks and any specific concern. Ask for independent read-only findings with the path, side, line range, trigger, observed impact, suggested fix, checks performed, uncertainty and score. Include the prior contract when relevant. Reviewers return their notes privately. Keep edits, external posts and approval actions out of the review assignment.

**Reconcile before writing**

- Check each claim against the reviewed revision. Follow the code, reproduce when practical and combine duplicates into one observation at the cause. Resolve disagreements by evidence. Drop refuted claims even if several reviewers repeated them.
- Keep the reviewer, round, head, score or `no score`, dissent and verification gaps in the private notes. Honour applicable review thresholds. A high score cannot clear a reproducible blocker.
- Use the council's output as input to the two personal messages. Do not import its headings, numeric scores or provider chatter into Paul's comments. If a separate council record is required and authorised, keep it distinct from the personal review and avoid duplicate reports. Flag any unresolved publication requirement to Paul.
- Reuse evidence for the same head. A second message about merge readiness is part of the same review. New rounds require the applicable instructions and genuinely new review work.
