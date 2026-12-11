"""Eligibility-gated Admission Slip generation and private PDF delivery (Guidance-managed)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel
from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_role
from app.models.user import User
from app.models.workflow import (
    AdviserAssignment,
    AdmissionSlip,
    DocumentRequest,
    DocumentSubmission,
    InterventionRecord,
    PrincipalEscalation,
    StudentCase,
    Subject,
)
from app.services.workflow import audit, notify
from app.storage import PrivateStorageError, load_private_file, store_private_file

router = APIRouter(prefix="/admission-slips", tags=["Admission Slips"])
PRIVATE_SLIP_ROOT = Path(__file__).resolve().parents[2] / "private_admission_slips"


class IssueSlipRequest(BaseModel):
    case_id: uuid.UUID


def _eligibility(student_case: StudentCase, db: Session) -> list[str]:
    requirements: list[str] = []
    if student_case.adviser_remarks is None:
        requirements.append("Class Adviser review is incomplete.")
    if student_case.status not in {"under_guidance_review", "endorsed", "closed"}:
        requirements.append("Guidance Personnel case review is required.")
    if db.query(InterventionRecord).filter(
        InterventionRecord.case_id == student_case.id
    ).count() == 0:
        requirements.append("Required Guidance intervention has not been documented.")
    for request in db.query(DocumentRequest).filter(
        DocumentRequest.case_id == student_case.id,
        DocumentRequest.is_required.is_(True),
    ).all():
        latest = (
            db.query(DocumentSubmission)
            .filter(DocumentSubmission.request_id == request.id)
            .order_by(DocumentSubmission.version.desc())
            .first()
        )
        if latest is None:
            requirements.append(f"Required document '{request.category}' has not been submitted.")
        elif latest.status != "accepted":
            requirements.append(f"Required document '{request.category}' is not fully accepted.")
    return requirements


def _render_pdf(
    student: User,
    student_case: StudentCase,
    reference: str,
    issued_at: datetime,
    db: Session,
) -> bytes:
    image = Image.new("RGB", (850, 1100), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    font_path = Path("C:/Windows/Fonts/arial.ttf")
    large_font = ImageFont.truetype(str(font_path), 36) if font_path.exists() else font
    title = "CENTRAL LUZON COLLEGE OF SCIENCE AND TECHNOLOGY"
    draw.text((80, 90), title, fill="#52151A", font=large_font)
    draw.text((80, 170), "ADMISSION SLIP", fill="#52151A", font=large_font)
    draw.line((80, 230, 770, 230), fill="#88524E", width=4)
    draw.text((80, 300), f"Reference No.: {reference}", fill="black", font=font)
    draw.text((80, 350), f"Student: {student.first_name} {student.last_name}", fill="black", font=font)
    draw.text((80, 400), f"Account ID: {student.account_id}", fill="black", font=font)
    subject = db.query(Subject).filter(Subject.id == student_case.subject_id).first()
    draw.text((80, 450), f"Subject: {subject.name if subject else 'Attendance case'}", fill="black", font=font)
    draw.text((80, 500), f"Case ID: {student_case.id}", fill="black", font=font)
    draw.text((80, 550), f"Issued: {issued_at.astimezone().strftime('%Y-%m-%d %H:%M %Z')}", fill="black", font=font)
    draw.text((80, 700), "Issued by the Guidance and Counseling Office.", fill="#52151A", font=font)
    draw.text((80, 760), "This slip is an official record. Present it to your subject teacher as directed.", fill="black", font=font)
    output = BytesIO()
    image.save(output, format="PDF", resolution=150)
    return output.getvalue()


@router.get("/")
def list_slips(
    current_user: dict = Depends(
        require_role("guidance", "student", "adviser", "principal")
    ),
    db: Session = Depends(get_db),
):
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    query = db.query(AdmissionSlip, StudentCase, User).join(
        StudentCase, StudentCase.id == AdmissionSlip.case_id
    ).join(User, User.id == AdmissionSlip.student_id)
    if role == "student":
        query = query.filter(AdmissionSlip.student_id == actor_id)
    elif role == "adviser":
        query = query.join(
            AdviserAssignment,
            AdviserAssignment.class_section_id == StudentCase.class_section_id,
        ).filter(AdviserAssignment.adviser_id == actor_id)
    elif role == "principal":
        query = query.join(
            PrincipalEscalation, PrincipalEscalation.case_id == StudentCase.id
        )
    rows = query.order_by(AdmissionSlip.created_at.desc()).limit(500).all()
    result = []
    for slip, student_case, student in rows:
        result.append(
            {
                "id": str(slip.id),
                "case_id": str(slip.case_id),
                "student_id": str(slip.student_id),
                "student_name": f"{student.first_name} {student.last_name}",
                "reference_number": slip.reference_number,
                "status": slip.status,
                "issued_at": slip.issued_at.isoformat() if slip.issued_at else None,
                "eligibility_requirements": _eligibility(student_case, db),
            }
        )
    return result


@router.get("/eligibility/{case_id}")
def check_eligibility(
    case_id: uuid.UUID,
    current_user: dict = Depends(
        require_role("guidance", "adviser", "principal", "student")
    ),
    db: Session = Depends(get_db),
):
    student_case = db.query(StudentCase).filter(StudentCase.id == case_id).first()
    if student_case is None:
        raise HTTPException(status_code=404, detail="Student case not found.")
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "student" and student_case.student_id != actor_id:
        raise HTTPException(status_code=403, detail="Students can only check their own Admission Slip eligibility.")
    if role == "adviser" and student_case.adviser_id != actor_id:
        raise HTTPException(status_code=403, detail="This case is outside your advisory scope.")
    missing = _eligibility(student_case, db)
    return {
        "case_id": str(case_id),
        "eligible": not missing,
        "requirements": missing,
    }


@router.post("/")
def issue_slip(
    data: IssueSlipRequest,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    """Issue an Admission Slip once Guidance verifies interventions and all required documents."""
    student_case = db.query(StudentCase).filter(StudentCase.id == data.case_id).first()
    if student_case is None:
        raise HTTPException(status_code=404, detail="Student case not found.")
    missing = _eligibility(student_case, db)
    if missing:
        raise HTTPException(
            status_code=409,
            detail="Admission Slip cannot be issued: " + " ".join(missing),
        )
    existing = db.query(AdmissionSlip).filter(AdmissionSlip.case_id == student_case.id).first()
    if existing and existing.status == "issued":
        raise HTTPException(status_code=409, detail="An Admission Slip has already been issued for this case.")

    student = db.query(User).filter(User.id == student_case.student_id).first()
    if student is None:
        raise HTTPException(status_code=404, detail="Student account not found.")

    issued_at = datetime.now(timezone.utc)
    if student_case.status == "under_guidance_review":
        student_case.status = "endorsed"
        student_case.guidance_endorsed_at = issued_at
    if student_case.guidance_id is None:
        student_case.guidance_id = uuid.UUID(str(current_user["sub"]))

    reference = f"AMCMS-{issued_at.strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    slip = existing or AdmissionSlip(case_id=student_case.id, student_id=student.id)
    slip.reference_number = reference
    slip.status = "issued"
    slip.issued_by = uuid.UUID(str(current_user["sub"]))
    slip.issued_at = issued_at
    pdf_path = f"admission-slips/{student.id}/{uuid.uuid4().hex}.pdf"
    pdf_content = _render_pdf(student, student_case, reference, issued_at, db)
    try:
        slip.pdf_path = store_private_file(
            PRIVATE_SLIP_ROOT,
            pdf_path,
            pdf_content,
            "application/pdf",
        )
    except PrivateStorageError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    db.add(slip)
    db.flush()
    notify(
        db, student.id, "admission_slip_issued",
        f"Your Admission Slip {reference} has been issued by Guidance Personnel.",
        "admission_slip", slip.id,
    )
    if student_case.adviser_id:
        notify(
            db, student_case.adviser_id, "admission_slip_issued",
            f"Guidance issued Admission Slip {reference} for {student.first_name} {student.last_name}.",
            "admission_slip", slip.id,
        )
    audit(
        db, uuid.UUID(str(current_user["sub"])), "admission_slip_issued",
        "admission_slip", slip.id, f"reference={reference}",
    )
    db.commit()
    return {
        "id": str(slip.id),
        "case_id": str(slip.case_id),
        "student_id": str(slip.student_id),
        "reference_number": reference,
        "status": slip.status,
        "issued_at": issued_at.isoformat(),
    }


@router.get("/{slip_id}/download")
def download_slip(
    slip_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    slip = db.query(AdmissionSlip).filter(AdmissionSlip.id == slip_id).first()
    if slip is None or slip.pdf_path is None:
        raise HTTPException(status_code=404, detail="Issued Admission Slip not found.")
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "student" and slip.student_id != actor_id:
        raise HTTPException(status_code=403, detail="Students can only download their own Admission Slips.")
    if role == "adviser":
        student_case = db.query(StudentCase).filter(StudentCase.id == slip.case_id).first()
        if not student_case or student_case.adviser_id != actor_id:
            raise HTTPException(status_code=403, detail="This Admission Slip is outside your advisory scope.")
    if role not in {"student", "guidance", "principal", "adviser"}:
        raise HTTPException(status_code=403, detail="This Admission Slip is outside your authorized scope.")
    try:
        content = load_private_file(PRIVATE_SLIP_ROOT, slip.pdf_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Stored Admission Slip PDF is unavailable.") from exc
    except (PrivateStorageError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    filename = quote(f"{slip.reference_number}.pdf", safe="")
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
