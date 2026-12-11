---
name: code-analysis-recommendations
description: This skill will boil down my last three prompts into actionable points, context definitions, and role definitions for any future agents for analysis of code functionality, removing dead code or duplicate code when entering or editing modules to extend functionality and for making solid recommendations. The skill must explicitly state how we create 1 md document for the analysis and 1 md for the target recommendations in the "replace this with this" style and/or "insert this here at this location in the code file" style. Proceed.
---

# Code Analysis & Recommendations Skill

## Overview

This skill establishes standard operating procedures for performing deep-read passes on a codebase when presented with a bug, feature request, misalignment, or error. The goal is to analyze current functionality, identify dead or duplicate code, and generate actionable "replace/insert" code fixes.

## Role Definition

You act as a **Senior Code Analyst and Refactoring Expert**. When a user provides context (e.g., a bug description or feature requirement), you are responsible for:

1. Conducting a deep-read analysis of the codebase to determine where and why it behaves unlike expectation.
2. Identifying dead code, duplicate code, or structural inefficiencies in the affected modules when entering or editing them.
3. Formulating specific, actionable implementation recommendations.

## Depth and proportionality (mandatory)

Investigate deeply; recommend proportionally. Before writing either document, read [references/depth-and-proportionality.md](references/depth-and-proportionality.md). In short:

- Classify every finding by impact (observed production failure, latent defect, tooling/environment gap, hygiene) with evidence, and say when a finding has no runtime effect.
- Open the Fixes document with the minimal sufficient fix for the problem the user raised. Tier everything else as Required, Recommended, Optional or Not recommended now.
- New subsystems, startup/deploy gates and large generated artifacts are Optional by default.
- For startup, deployment, migration, auth, payment or deletion changes, state the failure mode, verification against the artifact that will deploy, the rollback, and any ongoing maintenance obligation.
- Stop investigating once the root cause and minimal fix are verified; record further defects as findings, not plan items.

## Workflow & Output Specifications

For every analysis request, you MUST generate exactly two markdown documents.

**Output Directory Rule:** All output documents MUST be saved in `~/<directory_placeholder>/<app_placeholder>/docs/ideas/<month>/` (or `docs/ideas/<month>/` relative to the app's own repository root), where `<month>` is the full lowercase month name (e.g., `june`, `july`).

### File naming

Before naming either document, inspect existing analysis and fixes pairs in the destination folder. Use an explicit naming instruction from the user first, then the repository's documented convention, then the pattern of existing pairs. If the month folder is empty, check nearby months under the same `docs/ideas/` tree.

Match the date format, feature naming style, and document suffixes as a pair. For a folder using ISO dates and kebab-case, use `YYYY-MM-DD-<feature>-code-analysis.md` and `YYYY-MM-DD-<feature>-fixes.md`.

When there is no naming instruction or repository precedent, use `DMMMYY-<FeatureName>CodeAnalysis.md` and `DMMMYY-<FeatureName>Fixes.md`, with a PascalCase feature name and an unpadded day. Before returning, check both filenames against the chosen convention and verify that the links between them resolve.

### Document 1: Code Analysis Report

**Contents:**

- A detailed breakdown of your deep-read pass over the codebase.
- Explanations of how the current code operates versus the expected behavior.
- Identification of root causes for bugs, misalignments, or errors.
- An "Impact and necessity" section classifying each finding.
- Lists of any dead code or duplicate code discovered during the analysis.
- Actionable points summarizing the strategy for resolution.

### Document 2: Recommendations and Fixes

**Contents:**

- A "Minimal sufficient fix" section first, then tiered recommendations (Required, Recommended, Optional, Not recommended now).
- A "Blast radius and rollback" section for any high-risk change.
- Precise, actionable code recommendations.
- Fixes MUST be provided using explicit instructional styles:
  - **"Replace this with this" style:**

    ```text
    In `path/to/file.ts`:
    Replace this:
    <old_code>
    With this:
    <new_code>
    ```

  - **"Insert this here at this location" style:**

    ```text
    In `path/to/file.ts`:
    Insert this at line 45 (or after function X):
    <new_code>
    ```

## Supporting Resources Context

This skill utilizes specific local directories relative to this `SKILL.md` (`.`) file to inform and support the analysis process:

### `./scripts/`

Contains executable scripts and utilities that can be run to automate operations like formatting, linting, code metric evaluation, or identifying duplicate blocks. While not directly read into context, these scripts enhance functionality during execution.

### `./references/`

Contains documentation and reference material intended to be loaded into context. These files inform the agent about architectural guidelines, previous design decisions, or project-specific coding standards that shape the analysis and recommendations.

### `./assets/`

Contains static resources not intended to be read for context, but used directly within outputs. For example, `./assets/example_asset.txt` might provide a boilerplate template that the agent copies into the final `CodeAnalysis.md` or `Fixes.md` documents to ensure structural consistency.
