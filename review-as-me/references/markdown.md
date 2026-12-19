**Private review archive**

Resolve `$DEVELOPMENT_DIR` from the user's shell. Use the existing checkout at `$DEVELOPMENT_DIR/paul-code-reviews`. Its private GitHub origin is `paulnamalomba/paul-code-reviews`. Keep the archive separate from the repository under review.

**Choose the destination**

Use the PR's base repository and number from GitHub. Use a flat directory named after the repository at the archive root. For each PR select the matching directory below and write `#<number>.md` with the literal hash. Quote paths in shell commands. Use the reviewed PR number even when the review discusses other PRs or closes an issue.

- `computemore/queaudit-frontend` → `queaudit-frontend/`
- `computemore/queaudit-backend` → `queaudit-backend/`
- `computemore/queaudit-docserver` → `queaudit-docserver/`
- `computemore/queaudit-ci` → `queaudit-ci/`

For other repositories follow an existing archive convention or ask for the destination if ambiguous. Keep one file per PR. For a repeat review, inspect the file first. Update the same revision without duplication, or append a dated review for a new head. Preserve earlier evidence and user edits. Keep a single canonical PR link at the end.

**Write the review**

- Record the PR title, review date, reviewed head and comparison commit. For an export of an existing review preserve its original scope and evidence.
- Use the skill's short code comments with clickable, commit-pinned file and line references. Keep merge readiness separate. State checks actually performed and material gaps. Use bold emphasis without Markdown headings.
- End with a standalone link such as `[computemore/queaudit-frontend#213](https://github.com/computemore/queaudit-frontend/pull/213)`. Nothing follows the link. Check the URL, folder, filename, references and final line agree.

**Save and verify**

For Paul's requested private archive workflow, save locally and sync only the requested review files to the verified private origin when authorised. Honour local-only, draft-only and no-push instructions. Never post a PR comment or submit an approval merely because a document was requested.

Before pushing, verify the origin owner, repository, private visibility, branch and outgoing commits. Preserve unrelated edits and avoid publishing unrelated work. Check the diff, commit only the requested paths and push normally. Confirm the remote file matches the saved copy. Encode the literal hash as `%23` in GitHub file links. Return the local path and verified private link. If a safe sync is unavailable, report exactly what remains local.
