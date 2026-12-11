"""Reconcile the CIV Data roster to the CRS and assess master's readmission."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
import json
from pathlib import Path
import sys

from openpyxl import load_workbook

shared = Path(__file__).resolve().parents[2] / "pre-fec-standing" / "scripts"
if not (shared / "masters.py").is_file():
    raise SystemExit("Install pre-fec-standing beside pg-cont-standing for the shared CRS and rules code.")
sys.path.insert(0, str(shared))
from crs import CIV, Identity, read_crs
from intake import INACTIVE_STANDINGS, RESEARCH_COURSES, master_attempts, outcome
from masters import MASTER_EVIDENCE, RULES, choice, read_csv, recommend_master
from metrics import NOT_TAKEN

RESEARCH_STAGE = "CIV5109Z"
PAPER = "END5050X"
NO_NEW_CODE = INACTIVE_STANDINGS | {"LEAV", "RLOA", "QUAL", "QUAS", "UXAM", "SAT", "UNSAT"}
EVIDENCE_KEYS = ("empl_id", "plan", "year", "reference")


@dataclass
class RosterEntry:
    student: Identity
    supervisors: set[str] = field(default_factory=set)


def roster_records(path):
    entries = {}
    excluded = 0
    duplicate = 0
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(workbook["CIV Data"].values)
        headings = {str(name).strip(): index for index, name in enumerate(next(rows))}
        required = {"Student ID", "Campus ID", "Student Name", "Program Code", "Plan Code", "Department", "Supervisor Name"}
        if not required <= headings.keys():
            raise ValueError("CIV Data is missing required roster columns")
        for row in rows:
            if not row[headings["Student ID"]]:
                continue
            empl, campus, name, programme, plan, department, supervisor = (
                str(row[headings[key]] or "").strip() for key in (
                    "Student ID", "Campus ID", "Student Name", "Program Code",
                    "Plan Code", "Department", "Supervisor Name")
            )
            if department.upper() != "CIV" or not (plan.startswith("EM") and CIV.fullmatch(plan)):
                excluded += 1
                continue
            if not (empl.isdigit() and campus and name and programme == plan[:5]):
                raise ValueError("An in-scope CIV Data row has incomplete or inconsistent identifiers")
            key = empl, plan
            identity = Identity(campus, empl, name, plan)
            if key in entries:
                if entries[key].student != identity:
                    raise ValueError("Conflicting CIV Data identities for one student and plan")
                duplicate += 1
            else:
                entries[key] = RosterEntry(identity)
            if supervisor:
                entries[key].supervisors.add(supervisor)
    finally:
        workbook.close()
    return entries, excluded, duplicate


def crs_records(path, year):
    students, pages = read_crs(path)
    terms = defaultdict(list)
    for student in students:
        if student.career != "MAST":
            continue
        for term in student.terms:
            if term.year <= year:
                for plan in term.plans:
                    if plan.startswith("EM") and CIV.fullmatch(plan):
                        terms[(student.identity.empl, plan)].append((student.identity.campus, term))
    return terms, pages


def read_overrides(path, year, roster):
    if not path:
        return {}
    overrides = {}
    optional = (*MASTER_EVIDENCE, "enrolment")
    for line, row in read_csv(path, EVIDENCE_KEYS, optional):
        key = row["empl_id"], row["plan"].upper()
        if key not in roster or row["year"] != str(year) or not row["reference"] or key in overrides:
            raise ValueError(f"{path.name} row {line} has an unexpected key, duplicate or missing reference")
        choices = {**MASTER_EVIDENCE, "enrolment": {"active", "handled", "inactive"}}
        location = f"{path.name} row {line}"
        overrides[key] = {field: choice(row[field], allowed, field, location)
                          for field, allowed in choices.items() if row[field]}
        overrides[key]["reference"] = row["reference"]
    return overrides


def research_context(courses, rule):
    primary = [c for c in courses if c.code in RESEARCH_COURSES and not NOT_TAKEN.intersection(c.results)]
    preparation = [c for c in courses if c.code == RESEARCH_STAGE and not NOT_TAKEN.intersection(c.results)]
    evidence = primary or preparation
    if not evidence:
        return ("unknown" if rule.research_only else "na"), ""
    labels = []
    statuses = []
    for course in evidence:
        symbols = set(course.results)
        labels.append(f"{course.code} {' '.join(dict.fromkeys(course.results)) or 'unreported'}")
        if "UNS" in symbols or "UNSAT" in symbols or outcome(" ".join(course.results), course.pending) == "fail":
            statuses.append("unsat")
        elif "SAT" in symbols or outcome(" ".join(course.results), course.pending) == "pass":
            statuses.append("sat")
        else:
            statuses.append("unknown")
    status = "unsat" if "unsat" in statuses else "unknown" if "unknown" in statuses else "sat"
    if not primary:
        labels.append("dissertation preparation stage")
        if rule.research_only:
            status = "unknown"
    return status, ", ".join(labels)


def academic_case(entry, terms, regular, year, override):
    student = entry.student
    rule = RULES.get(student.plan)
    if not rule:
        return "REVIEW", None, None, "", "", "Verify the programme's readmission rules in the applicable handbook."
    research_codes = RESEARCH_COURSES | {RESEARCH_STAGE, PAPER}
    attempts, history_readable = master_attempts(terms, research_codes)
    current = [a for a in attempts if a.year == year]
    registered = sum((a.credits for a in current), Decimal(0))
    completed = sum((a.credits for a in current if a.result == "pass"), Decimal(0))
    pending = sum((a.credits for a in current if a.result == "pending"), Decimal(0))
    taught = f"{completed:f}/{registered:f} completed" if registered else "No taught credits registered"
    if pending:
        taught += f", {pending:f} pending"
    current_courses = [c for t in terms if t.year == year for c in t.courses]
    res, progress = research_context(current_courses, rule)
    # The roster carries supervisor assignments. The dated CRS carries grade evidence.
    # Verify faculty exceptions before treating this standard-rule recommendation as a posting decision.
    context = {
        "existing_standing": regular.standing,
        "coursework_complete": "yes" if history_readable else "unknown",
        "attempt_history_complete": "yes" if history_readable else "unknown",
        "research_progress": res,
        "post_exam_check": "clear",
        "senate_permission": "none",
    }
    context.update({k: v for k,v in override.items() if k in context})
    decision = recommend_master(student, context, attempts, year, year)
    justification = decision.justification
    if decision.code == "UNSAT" and "senate_permission" not in override:
        justification += " Verify any Senate permission before posting."
    if "reference" in override:
        justification += f" Additional evidence: {override['reference']}."
    return decision.code, float(registered), float(completed), taught, progress, justification


def assess(roster, history, year, overrides):
    results = []
    crs_current = {key for key, records in history.items() if any(
        term.year == year and term.session == "R" for _,term in records)}
    for key, entry in sorted(roster.items(), key=lambda item: (item[1].student.name.casefold(),item[0])):
        student = entry.student
        records = history.get(key, [])
        regular = [term for _,term in records if term.year == year and term.session == "R"]
        override = overrides.get(key,{})
        registered = completed = taught = research = None
        page = standing = None
        if any(campus != student.campus for campus,_ in records):
            code, justification = "REVIEW", "Student ID and plan match, but Campus ID differs. Reconcile the two sources."
        elif not regular:
            latest = max((term.year for _,term in records if term.session == "R"),default=None)
            code = "CHECK ENROLMENT"
            justification = f"No {year} regular-term registration for this student and plan in the CRS."
            if latest is not None:
                justification += f" Last regular term found: {latest}."
        elif len(regular) > 1:
            code, justification = "REVIEW", f"Multiple {year} regular-term records for the student and plan."
        else:
            reg = regular[0]
            page, standing = reg.page, reg.standing
            if standing in NO_NEW_CODE or override.get("enrolment") in {"handled", "inactive"}:
                code = "NO NEW CODE"
                why = f"CRS standing {standing}" if standing in NO_NEW_CODE else override["reference"]
                justification = f"{why}. Preserve the existing status and verify any later change before reassessment."
            else:
                code, registered, completed, taught, research, justification = academic_case(
                    entry,[term for _,term in records],reg,year,override
                )
        results.append([code, student.campus, student.empl, student.name, student.plan,
                        ", ".join(sorted(entry.supervisors)) or None, standing or None,
                        registered, completed, taught, research, page, justification])
    return results,len(crs_current & roster.keys()),len(crs_current-roster.keys())


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--crs",type=Path,required=True)
    cli.add_argument("--roster",type=Path,required=True,help="source workbook containing the CIV Data tab")
    cli.add_argument("--year",type=int,default=2026)
    cli.add_argument("--evidence",type=Path,help="optional verified case evidence CSV")
    cli.add_argument("--output",type=Path,required=True,help="private JSON for the workbook builder")
    args=cli.parse_args()
    if args.year!=2026:
        cli.error("Verify the handbook mapping before assessing a year other than 2026.")
    roster,excluded,duplicates=roster_records(args.roster)
    if not roster:
        cli.error("No CIV master's rows in the roster.")
    history,pages=crs_records(args.crs,args.year)
    overrides=read_overrides(args.evidence,args.year,roster)
    results,matched,outside=assess(roster,history,args.year,overrides)
    counts=Counter(row[0] for row in results)
    args.output.write_text(json.dumps({
        "year":args.year,"roster":args.roster.name,"crs":args.crs.name,
        "rows":results,"counts":counts,"matched":matched,"crs_outside_roster":outside,
        "non_master_rows":excluded,"duplicate_rows":duplicates,"pages":pages,
    }),encoding="utf8")
    print("Roster cases",len(results),"matched",matched,"CRS CIV outside roster",outside)
    print("Reconciled dispositions",dict(sorted(counts.items())))


if __name__=="__main__":
    main()
