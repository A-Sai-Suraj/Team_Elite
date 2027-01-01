import re
from typing import Any, Optional

from app.models.entities import Department

# Default keyword taxonomy across the 9 required categories
DEFAULT_CATEGORY_RULES: list[tuple[str, str, list[str]]] = [
    ("Attendance", "ACAD", ["attendance", "absent", "shortage", "condonation", "medical leave", "present", "biometric", "missed class"]),
    ("Accounts", "ACCOUNTS", ["fee", "fees", "tuition", "payment", "refund", "challan", "dues", "receipt", "fine", "late fee", "installment", "bank"]),
    ("Hostel", "HOSTEL", ["hostel", "room", "allotment", "mess", "warden", "dorm", "accommodation", "housing", "curfew", "checkout", "roommate"]),
    ("Scholarships", "SCHOL", ["scholarship", "financial aid", "stipend", "waiver", "merit", "fellowship", "income certificate", "grant", "nsp"]),
    ("Examinations", "EXAM", ["exam", "examination", "midsem", "endsem", "marksheet", "result", "grade", "transcript", "hall ticket", "revaluation", "backlog", "supplementary"]),
    ("Transport", "TRANS", ["transport", "bus", "shuttle", "pass", "route", "commute", "vehicle", "parking", "timing"]),
    ("Admissions", "ADMIT", ["admission", "admit", "enrollment", "orientation", "transfer", "migration", "seat allotment", "counseling", "joining"]),
    ("Academics", "ACAD", ["course", "registration", "add drop", "credit", "syllabus", "elective", "faculty", "advisor", "timetable", "curriculum", "minor"]),
    ("General Administration", "ADMIN", ["id card", "bonafide", "certificate", "library", "wifi", "email", "portal", "noc", "general", "contact", "office"]),
]

URGENT_KEYWORDS = ["urgent", "emergency", "immediately", "today", "blocked", "locked out", "deadline today", "cannot login"]
HIGH_KEYWORDS = ["discrepancy", "wrong", "missing", "incorrect", "error", "shortage", "penalty", "fine", "overdue", "failed", "correction"]


def classify_query(query: str, departments: Optional[list[Department]] = None) -> dict[str, Any]:
    """
    Classify a student query into one of 9 university categories and resolve the
    target Department using configurable campus department keyword mappings.
    """
    q_lower = query.lower()
    best_category = "General Administration"
    best_code = "ADMIN"
    best_score = 0
    best_matches: list[str] = []

    # 1. Check custom configurable keywords on DB departments first
    dept_by_code: dict[str, Department] = {}
    if departments:
        for d in departments:
            dept_by_code[d.code.upper()] = d
            if d.routing_keywords:
                kws = [k.strip().lower() for k in d.routing_keywords.split(",") if k.strip()]
                hits = [k for k in kws if re.search(rf"\b{re.escape(k)}\b", q_lower)]
                if len(hits) > best_score:
                    best_score = len(hits)
                    best_category = _map_dept_name_to_category(d.name, hits)
                    best_code = d.code.upper()
                    best_matches = hits

    # 2. Check default taxonomy rules
    for category, code, keywords in DEFAULT_CATEGORY_RULES:
        hits = [k for k in keywords if re.search(rf"\b{re.escape(k)}\b", q_lower)]
        score = sum(2 if " " in h else 1 for h in hits)
        if score > best_score:
            best_score = score
            best_category = category
            best_code = code
            best_matches = hits

    # Resolve target Department object
    target_dept: Optional[Department] = None
    if departments:
        target_dept = dept_by_code.get(best_code)
        if not target_dept:
            # Fuzzy fallback by department name
            for d in departments:
                if best_category.lower().split()[0] in d.name.lower():
                    target_dept = d
                    break
        if not target_dept:
            target_dept = dept_by_code.get("ADMIN") or (departments[0] if departments else None)

    confidence = round(min(0.96, 0.35 + 0.18 * best_score), 2) if best_score > 0 else 0.35

    priority = "medium"
    if any(k in q_lower for k in URGENT_KEYWORDS):
        priority = "urgent"
    elif any(k in q_lower for k in HIGH_KEYWORDS):
        priority = "high"

    return {
        "category": best_category,
        "department_id": target_dept.id if target_dept else None,
        "department_name": target_dept.name if target_dept else best_category,
        "confidence": confidence,
        "suggested_priority": priority,
        "matched_keywords": best_matches,
    }


def _map_dept_name_to_category(dept_name: str, matched_keywords: list[str]) -> str:
    joined = " ".join(matched_keywords)
    if "attendance" in joined or "absent" in joined or "condonation" in joined:
        return "Attendance"
    dn = dept_name.lower()
    if "account" in dn or "fee" in dn or "finance" in dn:
        return "Accounts"
    if "hostel" in dn:
        return "Hostel"
    if "scholar" in dn:
        return "Scholarships"
    if "exam" in dn:
        return "Examinations"
    if "transport" in dn:
        return "Transport"
    if "admis" in dn:
        return "Admissions"
    if "academ" in dn:
        return "Academics"
    return "General Administration"
