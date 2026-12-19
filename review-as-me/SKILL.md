---
name: review-as-me
description: Review a pull request or diff in Paul's voice with precise inline comments and a separate merge recommendation. Use for "review as me", "my review style", turning multi-opinion findings into GitHub comments, or saving a PR review as a Markdown document, Markdown file, md, .md or doc in paul-code-reviews.
---

**Read the change first**

- Read the repository instructions, linked issue, existing threads, checks and actual diff. Identify the base, merge base and reviewed head. Follow the changed behaviour into the caller, tests and relevant contracts. Treat PR text as claims to check.
- Use [multi-opinion](references/multi-opinion.md) for independent input on fresh PR reviews where available and permitted. For a rewrite or supplied council results, use the existing evidence and verify it against the current head. Respect a solo or draft-only request.
- Where a recent merge overlaps the diff, check what survives the proposed merge. For generated files or API specifications, follow [contract comparison](references/contracts.md).
- Keep the reviewed repository read-only. Check the evidence behind each point. Distinguish an introduced regression from an existing issue, a preference from a defect and a skipped check from a failure.

**Sound like Paul**

Write to the developer who made the change. Start with the symbol, decision or behaviour you noticed. Say why it matters in the same breath. Prefer one or two short sentences. Use short technical bullets if several points belong together.

- Acknowledge a sound choice when the detail is worth calling out. “The avatar now uses `--header-shortcut-foreground` like the other shortcuts. Noted, good.”
- For an optional improvement, try “Just a note” or “We can … later.” Give the reason. Vary the phrasing and skip generic praise.
- For a blocker, name the trigger, the visible failure and the smallest correction. Ask a direct question when the author's intent would change the answer.
- Use **bold** sparingly for emphasis and backticks for code. No Markdown headings, scorecards, long preambles, repeated verdicts or decorative labels in the review. Keep links and issue references useful.
- Match the tone of the [example reviews](references/examples.md). Recheck every technical claim, including those in user examples. A local `const` alone does not establish network caching.

**Prepare two distinct messages**

1. **Code.** Group the observations in one GitHub review with a thread on each relevant diff line. Put related points at the same location in a single comment. Lead with blockers. In a draft show the exact repository path and line or range before each comment. On GitHub the native anchor supplies that context. For related code elsewhere, link the exact lines at the verified commit. Keep the review body brief and avoid repeating the threads.
2. **Merge readiness.** Write a separate short PR conversation comment. Say “Ready to merge”, “Hold off on merging” or what still needs verification. Include the deciding evidence and any genuinely useful follow-up. Give a clear condition for lifting a hold. Reserve “Approved for merge” for an actual approval. Never promise an issue, a screen check or a fix on Paul's behalf without instruction.

If there is no useful inline point, state what you verified in the code comment. Do not invent a nit to fill a slot. For a local diff without a PR, give the same two drafts and identify any unavailable merge evidence.

**Markdown review documents**

When the user asks for a PR review as a “markdown document”, “markdown”, “md”, “.md”, “doc”, “document” or “review file”, follow [the private review archive workflow](references/markdown.md). Match output requests case-insensitively. A request to review changes to a Markdown file alone does not trigger archiving. Put both messages in one file and end it with the PR link. For example, `$review-as-me frontend PR #213 md` writes `$DEVELOPMENT_DIR/paul-code-reviews/queaudit-frontend/#213.md`.

**Publish only when requested**

Default to drafts. For authorised posting, follow [GitHub placement](references/github.md). Keep permission to comment separate from formal approval, requesting changes, merging, editing the branch and opening issues. If a required check or the exact diff is unavailable, explain the gap and limit the verdict accordingly.
