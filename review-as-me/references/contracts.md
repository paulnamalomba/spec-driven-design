**When two PRs touch the same contract**

Identify the earlier PR's actual merge commit, the current target tip and the candidate head. Check ancestry, including squash merges. Read the repository's generation instructions to find the authoritative specification, snapshots and generated clients.

1. Isolate the earlier change by comparing the merged result with its first parent. Read the candidate diff from its merge base. List overlapping operations by HTTP method and path, plus the schemas they reference.
2. Compare the current target with the proposed merge result. Use a verified merge preview for these exact revisions when available. An older branch missing a route may still preserve it after merging. If the merge conflicts or the result cannot be established, state the uncertainty.
3. Parse the JSON. Ignore object key order and formatting. Check operation IDs, parameters, auth, required fields, nullability, enums, response codes, media types and referenced schemas. Preserve meaningful array order. Trace renamed or deleted fields through generated types, parsers, callers and tests.
4. Check whether the producer, exported spec and consuming client agree. Use the project's focused verification in an isolated location if it writes files. Report checks actually run. If the authoritative source is unavailable, state which comparison remains open.
5. Anchor a finding at the changed operation, schema or generator input. Reference the prior merge and affected caller with commit-pinned lines. For a one-line JSON file add the JSON Pointer or operation name. Name a concrete failing consumer before calling a change a regression. A shared filename alone proves nothing.

For example, if a prior merge added a response and the candidate only reorders JSON keys, acknowledge the retained response if useful. If the merge drops that response and a caller relies on it, identify the exact response, caller and correction before recommending a hold.
