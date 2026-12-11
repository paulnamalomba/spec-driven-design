---
name: pg-cont-standing
description: Recommend SAT or UNSAT for UCT Civil Engineering master's readmission from a postgraduate Course Results Schedule and the CIV Data roster. Reconcile active enrolment, apply Handbook 7b, and produce a workbook with case justifications for convenor review.
---

# CIV master's readmission

Use this skill for Civil Engineering master's students in the **CIV Data** roster. Select full plans that begin with EM and end in CIV plus two digits. Match the roster to the current regular-term postgraduate CRS by Student ID, Campus ID and full plan. Combine repeated roster rows for the same student and plan, retaining supervisor names. Preserve cases already qualified, under examination, inactive or handled. Put unverified enrolments on **Roster Checks**.

## Inputs and dependencies

- A roster workbook with the **CIV Data** tab and Student ID, Campus ID, Student Name, Program Code, Plan Code, Department and Supervisor Name.
- The current postgraduate UCT CRS as searchable PDF or fixed-layout text with form-feed page breaks.
- Optional [verified case evidence](references/readmission.md#verified-case-evidence) for research progress, exam deadlines, Senate permission or other exceptions.
- Python 3.10+, openpyxl, and Poppler for PDFs. Keep pre-fec-standing in a sibling skill directory for the shared parser and programme rules. The workbook builder uses the bundled @oai/artifact-tool package.

## Run

Read the [readmission reference](references/readmission.md) and use the mapped 2026 edition. Work in a private local directory.

1. Run `python <pg-cont-standing>/scripts/pg_standing.py --year 2026 --crs <masters.pdf> --roster <roster.xlsx> --output <assessment.json>`. Supply `--evidence <faculty-evidence.csv>` when available.
2. Copy `scripts/build_workbook.mjs` to a private working directory with access to the bundled Node `node_modules`. Run `node build_workbook.mjs <assessment.json> <output.xlsx>`. Keep this workbook separate from the roster source.
3. Reconcile the workbook totals with the distinct CIV Data records. Check the evidence for each recommendation and review case. The programme or Faculty Office confirms the codes before posting.

The output contains **CIV Data**, a summary, and **SAT**, **UNSAT**, **REVIEW** and **Roster Checks** tabs. Rows record the plan, supervisor, CRS standing, annual coursework totals, research evidence, CRS page and justification. When decisions change, regenerate the workbook from verified evidence.

## Readmission checks

- Map the full plan to the applicable rule. Check that at least 50% of the recognised taught credits registered in the assessment year were completed. Assess pending grades and repeated coursework under the applicable programme rule.
- Check the recorded dissertation or project progress separately. CRS `GIP / SAT` or `GIP / UNS` provides supervisor progress evidence. Plain `GIP` gives an unresolved research result. Use a dissertation-preparation progress grade where it is the recorded current research stage.
- Give draft **SAT** when the applicable checks are met, **UNSAT** when an evidenced requirement is unmet under the standard rules, or **REVIEW** when evidence could change the result. Check Senate permissions and post-examination deadlines before posting an adverse decision.
