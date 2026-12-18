**Anchor the code review**

- Read the full patch and existing review threads. For each observation keep the reviewed head SHA, exact path as GitHub shows it, line, side and optional start line. Use the smallest range that explains the point.
- For additions and retained context use the new file's line numbers on RIGHT. For a deletion use the old file's line numbers on LEFT. Count from the hunk's old and new starts. Context advances both counters, additions only the new one and deletions only the old one. Never use a patch offset as a line number.
- Confirm the line is commentable in the current diff. For a range use one side of one hunk. For unchanged supporting code or an unavailable anchor, use a permalink such as `https://github.com/OWNER/REPO/blob/SHA/path/to/file.ts#L42-L48` with the full verified commit for that file. Prefer an exact link in the review body over a thread on an unrelated line.
- Read existing comments first. Reuse an existing thread when adding evidence on the same point. Leave resolved discussions alone unless the problem returned.

**When authorised to post**

1. Recheck the head, base and pending reviews. If revisions moved, refresh the relevant comparison and relocate the comments before publishing. Preserve any pending review written by the user.
2. Use the native review interface or a GitHub review submission with `commit_id`, `event` and `comments[]`. Each inline comment needs `path`, `line`, `side` and `body`. Add `start_line` and `start_side` only for a range. Default to `COMMENT`. Submit `APPROVE` or `REQUEST_CHANGES` only when separately authorised, supported by the findings and permitted by GitHub. If a formal action is unavailable, say so.
3. Verify the submitted review and threads. Recheck checks and head before placing the short readiness message in the PR conversation. On a changed head, withhold the old verdict until rechecked. Do not edit the PR description.
4. Read back both messages and return their links. On a timeout or partial failure, reconcile what landed before retrying only the missing item. If native threads are unavailable, preserve the pinned links in one code comment and keep readiness separate. Disclose that fallback.
