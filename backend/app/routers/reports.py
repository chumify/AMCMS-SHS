"""Reports router for generating real attendance and intervention reports."""

from __future__ import annotations

import csv
import io
import uuid
from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_role
from app.models.attendance import AttendanceRecord, AttendanceSession
from app.models.workflow import (
    AdviserAssignment,
    ClassSection,
    InterventionRecord,
    PrincipalEscalation,
    StudentCase,
    StudentEnrollment,
)

router = APIRouter(prefix="/reports", tags=["Reports"])


def _pct(numerator: int, denominator: int) -> float:
    return round((numerator / denominator) * 100, 1) if denominator > 0 else 0.0


def _scoped_sessions(
    db: Session,
    current_user: dict,
    class_name: str | None = None,
    month: str | None = None,
) -> list[AttendanceSession]:
    query = db.query(AttendanceSession)
    role = current_user.get("role")
    user_id = uuid.UUID(str(current_user["sub"]))

    if role == "teacher":
        query = query.filter(AttendanceSession.teacher_id == user_id)
    elif role == "adviser":
        assigned = [
            row[0]
            for row in db.query(ClassSection.name)
            .join(AdviserAssignment, AdviserAssignment.class_section_id == ClassSection.id)
            .filter(AdviserAssignment.adviser_id == user_id)
            .all()
        ]
        if assigned:
            query = query.filter(AttendanceSession.class_name.in_(assigned))
        else:
            return []

    if class_name:
        query = query.filter(AttendanceSession.class_name == class_name)

    sessions = query.order_by(AttendanceSession.created_at.desc()).all()
    if month:
        sessions = [
            s for s in sessions if s.created_at and s.created_at.strftime("%Y-%m") == month
        ]
    return sessions


def _build_attendance_report(
    db: Session,
    current_user: dict,
    class_name: str | None = None,
    month: str | None = None,
) -> dict:
    sessions = _scoped_sessions(db, current_user, class_name=class_name, month=month)
    session_ids = [s.id for s in sessions]
    session_map = {s.id: s for s in sessions}

    records: list[AttendanceRecord] = []
    if session_ids:
        records = (
            db.query(AttendanceRecord)
            .filter(AttendanceRecord.session_id.in_(session_ids))
            .all()
        )

    # Enrollment counts per section name
    enrolled_by_section: dict[str, int] = defaultdict(int)
    for sec_name, count_val in (
        db.query(ClassSection.name, StudentEnrollment.student_id)
        .join(StudentEnrollment, StudentEnrollment.class_section_id == ClassSection.id)
        .filter(StudentEnrollment.is_active.is_(True))
        .all()
    ):
        enrolled_by_section[sec_name] += 1

    # Totals
    counts = {"present": 0, "late": 0, "absent": 0, "excused": 0}
    by_section: dict[str, dict] = defaultdict(
        lambda: {"sessions": set(), "present": 0, "late": 0, "absent": 0, "excused": 0}
    )
    by_subject: dict[str, dict] = defaultdict(
        lambda: {"sessions": set(), "present": 0, "late": 0, "absent": 0, "excused": 0}
    )
    by_month: dict[str, dict] = defaultdict(
        lambda: {"present": 0, "late": 0, "absent": 0, "excused": 0}
    )

    for s in sessions:
        by_section[s.class_name]["sessions"].add(s.id)
        by_subject[s.subject_name]["sessions"].add(s.id)

    for r in records:
        s = session_map.get(r.session_id)
        if not s:
            continue
        st = r.status if r.status in counts else "absent"
        counts[st] += 1
        by_section[s.class_name][st] += 1
        by_subject[s.subject_name][st] += 1
        m_key = s.created_at.strftime("%Y-%m") if s.created_at else "Unknown"
        by_month[m_key][st] += 1

    total_records = sum(counts.values())
    attended = counts["present"] + counts["late"] + counts["excused"]

    all_sections = sorted(
        {row[0] for row in db.query(ClassSection.name).all()}
        | {s.class_name for s in sessions}
    )
    all_months = sorted(
        {s.created_at.strftime("%Y-%m") for s in sessions if s.created_at},
        reverse=True,
    )

    section_rows = []
    for sec_name, data in sorted(by_section.items()):
        sec_total = data["present"] + data["late"] + data["absent"] + data["excused"]
        sec_attended = data["present"] + data["late"] + data["excused"]
        section_rows.append(
            {
                "class_name": sec_name,
                "enrolled": enrolled_by_section.get(sec_name, 0),
                "sessions": len(data["sessions"]),
                "present": data["present"],
                "late": data["late"],
                "absent": data["absent"],
                "excused": data["excused"],
                "attendance_rate": _pct(sec_attended, sec_total),
            }
        )

    subject_rows = []
    for subj_name, data in sorted(by_subject.items()):
        subj_total = data["present"] + data["late"] + data["absent"] + data["excused"]
        subj_attended = data["present"] + data["late"] + data["excused"]
        subject_rows.append(
            {
                "subject_name": subj_name,
                "sessions": len(data["sessions"]),
                "present": data["present"],
                "late": data["late"],
                "absent": data["absent"],
                "excused": data["excused"],
                "attendance_rate": _pct(subj_attended, subj_total),
            }
        )

    month_rows = []
    for m_key, data in sorted(by_month.items(), reverse=True):
        m_total = data["present"] + data["late"] + data["absent"] + data["excused"]
        m_attended = data["present"] + data["late"] + data["excused"]
        month_rows.append(
            {
                "month": m_key,
                "present": data["present"],
                "late": data["late"],
                "absent": data["absent"],
                "excused": data["excused"],
                "attendance_rate": _pct(m_attended, m_total),
            }
        )

    return {
        "report_type": "DepEd School Form 2 (SF2)",
        "generated_by": current_user.get("sub"),
        "role": current_user.get("role"),
        "summary": {
            "total_sessions": len(sessions),
            "total_records": total_records,
            "present": counts["present"],
            "late": counts["late"],
            "absent": counts["absent"],
            "excused": counts["excused"],
            "attendance_rate": _pct(attended, total_records),
            "on_time_rate": _pct(counts["present"], total_records),
        },
        "by_section": section_rows,
        "by_subject": subject_rows,
        "monthly_trends": month_rows,
        "sections": all_sections,
        "months": all_months,
    }


@router.get("/attendance")
async def attendance_report(
    class_name: str | None = Query(default=None),
    month: str | None = Query(default=None),
    current_user: dict = Depends(
        require_role("registrar", "principal", "admin", "adviser", "teacher"),
    ),
    db: Session = Depends(get_db),
):
    """Return aggregated attendance analytics and SF2-ready summaries."""
    return _build_attendance_report(db, current_user, class_name=class_name, month=month)


@router.get("/attendance/export")
async def export_attendance_report(
    class_name: str | None = Query(default=None),
    month: str | None = Query(default=None),
    current_user: dict = Depends(
        require_role("registrar", "principal", "admin", "adviser", "teacher"),
    ),
    db: Session = Depends(get_db),
):
    """Export attendance summary as a CSV file."""
    report = _build_attendance_report(db, current_user, class_name=class_name, month=month)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Class Section", "Enrolled", "Sessions", "Present", "Late", "Absent", "Excused", "Attendance Rate (%)"]
    )
    for row in report["by_section"]:
        writer.writerow(
            [
                row["class_name"],
                row["enrolled"],
                row["sessions"],
                row["present"],
                row["late"],
                row["absent"],
                row["excused"],
                row["attendance_rate"],
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="amcms-attendance-sf2.csv"'},
    )


def _build_intervention_report(db: Session, current_user: dict) -> dict:
    cases = db.query(StudentCase).all()
    interventions = db.query(InterventionRecord).all()
    escalations = db.query(PrincipalEscalation).all()

    status_counts: dict[str, int] = defaultdict(int)
    for c in cases:
        status_counts[c.status] += 1

    level_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for item in interventions:
        if item.level in level_counts:
            level_counts[item.level] += 1

    total_cases = len(cases)
    resolved_cases = status_counts["endorsed"] + status_counts["slip_issued"] + status_counts["closed"]

    return {
        "report_type": "Institutional Early Intervention Summary",
        "generated_by": current_user.get("sub"),
        "role": current_user.get("role"),
        "summary": {
            "total_cases": total_cases,
            "pending_adviser": status_counts["pending_adviser"],
            "under_guidance": status_counts["forwarded_guidance"] + status_counts["under_guidance_review"],
            "endorsed": status_counts["endorsed"],
            "slip_issued": status_counts["slip_issued"],
            "escalated": len(escalations),
            "total_interventions": len(interventions),
            "resolved_rate": _pct(resolved_cases, total_cases),
        },
        "by_level": [
            {"level": lvl, "count": cnt} for lvl, cnt in sorted(level_counts.items())
        ],
    }


@router.get("/interventions")
async def intervention_report(
    current_user: dict = Depends(
        require_role("guidance", "principal"),
    ),
    db: Session = Depends(get_db),
):
    """Return early intervention and drop-out prevention summaries."""
    return _build_intervention_report(db, current_user)


@router.get("/interventions/export")
async def export_intervention_report(
    current_user: dict = Depends(
        require_role("guidance", "principal"),
    ),
    db: Session = Depends(get_db),
):
    """Export early intervention summary as a CSV file."""
    report = _build_intervention_report(db, current_user)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Metric", "Value"])
    for k, v in report["summary"].items():
        writer.writerow([k, v])
    writer.writerow([])
    writer.writerow(["Intervention Level", "Recorded Count"])
    for row in report["by_level"]:
        writer.writerow([f"Level {row['level']}", row["count"]])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="amcms-intervention-summary.csv"'},
    )
