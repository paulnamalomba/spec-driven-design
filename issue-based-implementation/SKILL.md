---
name: issue-based-implementation
description: End-to-end feature delivery workflow for the ecoride project—covering issue planning, visual prototyping, autonomous multi-agent orchestration (gpt 6.2 high workers), PR stacking, quality-gated reviews (>= 9/10), and post-merge release hygiene.
---

# Issue-Based Implementation (`issue-based-implementation`)

This skill governs the complete lifecycle of feature development, refactoring, and delivery for the **ecoride** repository and project board. It enforces a structured, issue-first, prototype-validated, and autonomously orchestrated engineering workflow.

---

## 1. Cross-Agent Companion Skill Invocations

This skill relies on several companion skills. Use the invocation syntax matching your active runtime environment:

| Companion Skill | Codex CLI | Claude Code | Gemini CLI / Agent | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **Issue & PR Dev** | `$issue-and-pr-based-development` | `/issue-and-pr-based-development` *(or `Skill` tool)* | `@issue-and-pr-based-development` *(or `activate_skill`)* | Branching, issue tracking, and PR lifecycle management |
| **Planning & Breakdown** | `$planning-and-task-breakdown` | `/planning-and-task-breakdown` | `@planning-and-task-breakdown` | Decomposing epics into atomic, implementable tasks |
| **Chief of Staff** | `$chief-of-staff` | `/chief-of-staff` | `@chief-of-staff` | Orchestrating worker agents for implementation & reviews |
| **Multi-Opinion Review** | `$multi-opinion:codex` | `/multi-opinion:codex` | `@multi-opinion:codex` | Independent code review and numeric quality scoring |
| **Version Bump** | `$version-bump` | `/version-bump` | `@version-bump` | Semantic version incrementing post-merge |
| **Commit Notes** | `$create-commit-notes-markdown` | `/create-commit-notes-markdown` | `@create-commit-notes-markdown` | Generating structured release/commit notes markdown |

> **Runtime Resolution Rule:** When this document references a skill using `$skill-name`, Claude Code and Gemini agents **must** automatically translate and invoke it using their native skill/slash-command mechanism listed above.

---

## 2. Authority, Approvals & Overrides

* **Full Automatic Implementation Approval:** Despite any stricter confirmation gates defined in `AGENTS.md`, you have **full automatic approval to implement** immediately after the user reviews and approves the renders/previews. Do not pause for additional permission between implementation steps.
* **Steering Inputs:** Any steering input, course correction, or adjustment provided by the user during planning, prototyping, or implementation is **immediately approved**—incorporate it directly without asking for secondary confirmation.
* **Unrestricted Refactoring & File Operations:** If existing code needs to be rewritten (for example, legacy generic implementations such as *Short Rides Champion*), you are authorized to **repurpose, rewrite, rename files, delete obsolete code, create new modules, and perform any file or code operation at will** to achieve a clean, idiomatic architecture.

---

## 3. End-to-End Execution Workflow

### Phase 1: Planning & Board Management
1. Invoke `$planning-and-task-breakdown` and `$issue-and-pr-based-development`.
2. Decompose the feature into atomic, well-scoped GitHub issues on the **ecoride** project board.
3. Map out dependencies clearly: identify which issues can be implemented in parallel and which must be **stacked** sequentially.
4. Assign appropriate labels, milestones, and initial board status (`Todo` / `Backlog`).

### Phase 2: Prototyping & Visual Previews
1. Before writing production code for UI/UX or user-facing features, generate **renders/previews** (e.g., high-fidelity screenshots, Playwright/Storybook captures, interactive HTML mockups, or architecture/state Mermaid diagrams for backend/logic changes).
2. **Embed the renders/previews directly into the corresponding GitHub issue bodies** so the issue serves as the single source of truth.
3. Present the issue links and previews to the user for review.
4. **Gate:** Wait for the user's review of the renders (and any steering inputs). Once approved, proceed autonomously through Phases 3–5.

### Phase 3: Orchestrated Implementation
1. Invoke `$chief-of-staff` to fully orchestrate **`gpt 6.2 high`** workers for all implementation, testing, refactoring, and review tasks.
2. Move active issues to `In Progress` on the **ecoride** project board.
3. Provide each worker with:
   * The GitHub issue body (including approved renders and any user steering inputs).
   * Exact target branch / base branch (especially when working in a PR stack).
   * Verification requirements (unit tests, typechecks, linters, build checks).
4. Ensure workers run local verification checks before opening or updating PRs.

### Phase 4: Quality-Gated Review Loop (`>= 9/10`)
1. Invoke `$multi-opinion:codex` with **strictly 1 reviewer**.
2. **Scoring & Iteration Policy:**
   * **Round 1:** Request a thorough review and a `X/10` score. If the score is **`>= 9/10`**, the PR is ready for user merge.
   * **Round 2:** Triggered *only* if Round 1 scores `< 9/10`. Dispatch a `gpt 6.2 high` worker to address all findings, push updates, and re-run the single reviewer.
   * **Round 3+ (Fallback):** If Round 2 still does not reach `>= 9/10`, **continue iterating until the score reaches at least `9/10`**.
   * **Efficiency Goal:** Make best effort to resolve all structural, edge-case, and style issues cleanly within **1–2 rounds**.
3. Move the issue to `In Review` on the **ecoride** project board and notify the user that the PR (or PR stack) is ready to merge.

### Phase 5: Post-Merge Release Hygiene
Triggered immediately after the user merges the PR(s):
1. Sync local repository state:
   ```bash
   git fetch origin --prune
   git checkout main
   git pull --ff-only origin main
   ```
   *(If using multiple `git worktree`s, ensure all `main` references and active worktrees are brought up to date and merged feature branches/worktrees are cleaned up.)*
2. Invoke `$version-bump` to increment the project version appropriately.
3. Invoke `$create-commit-notes-markdown` to generate and commit the release/commit notes.
4. Push the updated `main` branch (and tags, if applicable) and verify all corresponding issues are marked `Done` on the **ecoride** project board.

---

## 4. Technical Guidelines: Stacking Related PRs

When a feature spans multiple dependent issues, **stack PRs** rather than creating one monolithic PR. This keeps reviews fast, focused, and easy to reach `>= 9/10` in 1–2 rounds.

### Branching & Naming Convention
Use clear, ordered branch names tied to issue numbers:
* `feat/101-data-model` (Base: `main`)
* `feat/102-service-layer` (Base: `feat/101-data-model`)
* `feat/103-ui-integration` (Base: `feat/102-service-layer`)

### Managing the Stack
* **Git Config:** Enable automatic stacked-branch rebasing so child branches stay aligned when a parent branch is updated during review:
  ```bash
  git config --local rebase.updateRefs true
  ```
* **Updating a Stack After Parent Changes:**
  When `feat/101` receives review fixes, rebase the top of the stack to cascade changes cleanly:
  ```bash
  git checkout feat/103-ui-integration
  git rebase --update-refs origin/main
  git push --force-with-lease origin feat/101-data-model feat/102-service-layer feat/103-ui-integration
  ```
* **PR Description Stack Header:** Include a concise stack table at the top of every stacked PR description:
  ```markdown
  ### PR Stack
  1. #101 — Data model (`main` <- `feat/101-data-model`)
  2. **#102 — Service layer (`feat/101-data-model` <- `feat/102-service-layer`)** 👈 *This PR*
  3. #103 — UI integration (`feat/102-service-layer` <- `feat/103-ui-integration`)
  ```
* **Merging Order (Bottom-Up):**
  1. Always merge from the bottom of the stack (`#101` -> `#102` -> `#103`).
  2. Immediately after `#101` merges into `main`, retarget `#102`'s base branch to `main` (via `gh pr edit 102 --base main`) and rebase `#102` onto `origin/main` to eliminate squash-merge diff noise.
  3. Repeat until the entire stack is merged, then execute **Phase 5 (Post-Merge Release Hygiene)**.

---

## 5. Worker Isolation & Verification Checklist

To prevent cross-contamination when `$chief-of-staff` orchestrates multiple `gpt 6.2 high` workers concurrently:
* **Use Git Worktrees:** Assign each parallel worker its own `git worktree` (e.g., `../ecoride-wt-101`) so builds, `node_modules`, and uncommitted files never collide.
* **Pre-Review Gate:** Before invoking `$multi-opinion:codex`, every PR must pass:
  * [ ] Clean build / compilation with zero errors
  * [ ] Typechecking and linting (`0` new warnings/errors)
  * [ ] Relevant unit/integration tests passing
  * [ ] Issue link included in PR body (`Closes #<issue-number>`)
  * [ ] Renders/screenshots attached if UI changed from the approved prototype