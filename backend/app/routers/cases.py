"""Role-scoped attendance referrals, guidance cases, and interventions."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import require_role
from app.models.attendance import AttendanceRecord
from app.models.user import Student, User
from app.models.workflow import (
    AdviserAssignment,
    AdmissionSlip,
    ClassSection,
    DocumentRequest,
    DocumentReview,
    DocumentSubmission,
    InterventionLevel,
    InterventionRecord,
    PrincipalEscalation,
    StudentCase,
    Subject,
)
from app.services.workflow import audit, notify

router = APIRouter(prefix="/cases", tags=["Cases & Interventions"])


class AdviserReviewRequest(BaseModel):
    remarks: str = Field(min_length=3, max_length=4000)
    decision: str = Field(pattern="^(verify|return_for_correction)$")


class GuidanceReviewRequest(BaseModel):
    remarks: str = Field(min_length=3, max_length=4000)


class InterventionRequest(BaseModel):
    level: int = Field(ge=1, le=4)
    activity: str = Field(min_length=3, max_length=4000)
    outcome: str | None = Field(default=None, max_length=4000)


class DocumentRequestCreate(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    due_date: datetime | None = None
    requires_guidance_review: bool = True
    is_required: bool = True


class LevelConfiguration(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=2, max_length=4000)
    criteria: str = Field(default="", max_length=4000)
    responsible_personnel: str = Field(default="", max_length=1000)
    required_activities: str = Field(default="", max_length=4000)
    required_documents: str = Field(default="", max_length=4000)
    follow_up_schedule: str = Field(default="", max_length=1000)
    completion_requirements: str = Field(default="", max_length=4000)
    escalation_conditions: str = Field(default="", max_length=4000)


class AdviserAssignmentCreate(BaseModel):
    class_section_id: uuid.UUID
    adviser_id: uuid.UUID


def _case_by_id(db: Session, case_id: uuid.UUID) -> StudentCase:
    record = db.query(StudentCase).filter(StudentCase.id == case_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Student case not found.")
    return record


def _authorize_case(
    student_case: StudentCase,
    current_user: dict,
    db: Session,
    *,
    allow_admin: bool = False,
) -> None:
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "student" and student_case.student_id == actor_id:
        return
    if role == "teacher" and student_case.teacher_id == actor_id:
        return
    if role == "adviser" and student_case.adviser_id == actor_id:
        return
    if role == "guidance" and student_case.status in {
        "forwarded_guidance", "under_guidance_review", "endorsed", "closed"
    }:
        return
    if role == "principal" and db.query(PrincipalEscalation).filter(
        PrincipalEscalation.case_id == student_case.id
    ).first():
        return
    if allow_admin and role == "admin":
        return
    raise HTTPException(status_code=403, detail="This case is outside your authorized scope.")


def _case_response(student_case: StudentCase, db: Session) -> dict:
    student = db.query(User).filter(User.id == student_case.student_id).first()
    student_profile = db.query(Student).filter(Student.user_id == student_case.student_id).first()
    subject = db.query(Subject).filter(Subject.id == student_case.subject_id).first()
    section = db.query(ClassSection).filter(ClassSection.id == student_case.class_section_id).first()
    record = db.query(AttendanceRecord).filter(
        AttendanceRecord.id == student_case.trigger_record_id
    ).first()
    levels = (
        db.query(InterventionRecord)
        .filter(InterventionRecord.case_id == student_case.id)
        .order_by(InterventionRecord.created_at.desc())
        .all()
    )
    docs = db.query(DocumentRequest).filter(DocumentRequest.case_id == student_case.id).all()
    return {
        "id": str(student_case.id),
        "student_id": str(student_case.student_id),
        "student_name": (
            f"{student.honorific + ' ' if student and student.honorific else ''}"
            f"{student.first_name} {student.last_name}" if student else "Unknown student"
        ),
        "student_number": (
            student_profile.student_id_number
            if student_profile
            else student.account_id if student else ""
        ),
        "year_level": student_profile.grade_level if student_profile else None,
        "section": student_profile.section if student_profile else None,
        "subject_id": str(student_case.subject_id),
        "subject_name": subject.name if subject else "",
        "class_name": section.name if section else "",
        "teacher_id": str(student_case.teacher_id),
        "adviser_id": str(student_case.adviser_id) if student_case.adviser_id else None,
        "guidance_id": str(student_case.guidance_id) if student_case.guidance_id else None,
        "academic_year": student_case.academic_year,
        "absence_count": student_case.absence_count,
        "trigger_record_id": str(student_case.trigger_record_id),
        "trigger_record_status": record.status if record else None,
        "status": student_case.status,
        "adviser_remarks": student_case.adviser_remarks,
        "guidance_remarks": student_case.guidance_remarks,
        "intervention_level": student_case.intervention_level,
        "guidance_endorsed_at": (
            student_case.guidance_endorsed_at.isoformat()
            if student_case.guidance_endorsed_at
            else None
        ),
        "interventions": [
            {
                "id": str(item.id),
                "level": item.level,
                "activity": item.activity,
                "outcome": item.outcome,
                "conducted_by": str(item.conducted_by),
                "created_at": item.created_at.isoformat() if item.created_at else None,
            }
            for item in levels
        ],
        "document_request_count": len(docs),
        "created_at": student_case.created_at.isoformat(),
    }


@router.get("/")
def list_cases(
    current_user: dict = Depends(
        require_role("guidance", "adviser", "teacher", "principal", "student")
    ),
    db: Session = Depends(get_db),
):
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    query = db.query(StudentCase)
    if role == "student":
        query = query.filter(StudentCase.student_id == actor_id)
    elif role == "teacher":
        query = query.filter(StudentCase.teacher_id == actor_id)
    elif role == "adviser":
        query = query.filter(StudentCase.adviser_id == actor_id)
    elif role == "guidance":
        query = query.filter(
            StudentCase.status.in_(
                ["forwarded_guidance", "under_guidance_review", "endorsed", "closed"]
            )
        )
    elif role == "principal":
        query = query.join(
            PrincipalEscalation, PrincipalEscalation.case_id == StudentCase.id
        )
    cases = query.order_by(StudentCase.created_at.desc()).limit(500).all()
    return [_case_response(item, db) for item in cases]


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
def request_referral_evaluation(
    current_user: dict = Depends(require_role("teacher")),
):
    """Threshold referrals are created transactionally when a teacher finalizes a session."""
    raise HTTPException(
        status_code=409,
        detail="Referrals are created automatically when the second same-subject absence is finalized.",
    )


@router.get("/{case_id:uuid}")
def get_case(
    case_id: uuid.UUID,
    current_user: dict = Depends(
        require_role("guidance", "adviser", "teacher", "principal", "student")
    ),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    return _case_response(student_case, db)


@router.post("/{case_id}/adviser-review")
def adviser_review(
    case_id: uuid.UUID,
    data: AdviserReviewRequest,
    current_user: dict = Depends(require_role("adviser")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    if student_case.status not in {
        "pending_adviser", "under_adviser_review", "document_received", "escalated"
    }:
        raise HTTPException(status_code=409, detail="This referral is no longer awaiting adviser review.")

    latest_submissions = (
        db.query(DocumentSubmission)
        .filter(DocumentSubmission.case_id == student_case.id)
        .order_by(DocumentSubmission.uploaded_at.desc())
        .all()
    )
    if data.decision == "verify":
        needs_review = []
        seen_requests: set[uuid.UUID] = set()
        for submission in latest_submissions:
            if submission.request_id in seen_requests:
                continue
            seen_requests.add(submission.request_id)
            if submission.status not in {"adviser_review", "guidance_review", "accepted"}:
                needs_review.append(submission.original_filename)
        if needs_review:
            raise HTTPException(
                status_code=409,
                detail="Review submitted documents before forwarding: " + ", ".join(needs_review),
            )
        student_case.status = "verified"
    else:
        student_case.status = "returned_for_correction"
    student_case.adviser_remarks = data.remarks
    student_case.adviser_id = uuid.UUID(str(current_user["sub"]))
    audit(
        db, student_case.adviser_id, "adviser_review_recorded", "case", student_case.id,
        f"decision={data.decision}; remarks={data.remarks}",
    )
    notify(
        db, student_case.student_id, "adviser_review",
        f"Your {db.query(Subject).filter(Subject.id == student_case.subject_id).first().name} referral was reviewed by the Class Adviser.",
        "case", student_case.id,
    )
    notify(
        db, student_case.teacher_id, "adviser_review",
        f"The Class Adviser reviewed the referral for {student_case.absence_count} absences.",
        "case", student_case.id,
    )
    db.commit()
    return _case_response(student_case, db)


@router.post("/{case_id}/forward")
def forward_to_guidance(
    case_id: uuid.UUID,
    current_user: dict = Depends(require_role("adviser")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    if student_case.status != "verified":
        raise HTTPException(
            status_code=409,
            detail="Complete adviser review and accept all submitted documents before forwarding.",
        )
    if db.query(DocumentRequest).filter(
        DocumentRequest.case_id == student_case.id,
        DocumentRequest.is_required.is_(True),
    ).count():
        required_requests = db.query(DocumentRequest).filter(
            DocumentRequest.case_id == student_case.id,
            DocumentRequest.is_required.is_(True),
        ).all()
        for request in required_requests:
            latest = (
                db.query(DocumentSubmission)
                .filter(DocumentSubmission.request_id == request.id)
                .order_by(DocumentSubmission.version.desc())
                .first()
            )
            if latest is None or latest.status not in {"guidance_review", "accepted"}:
                raise HTTPException(
                    status_code=409,
                    detail="A required document is missing or has not passed adviser review.",
                )
    student_case.status = "forwarded_guidance"
    for guidance_user in db.query(User).filter(User.role == "guidance", User.is_active):
        notify(
            db, guidance_user.id, "referral_forwarded",
            f"A Class Adviser forwarded a {student_case.absence_count}-absence referral for guidance review.",
            "case", student_case.id,
        )
    audit(
        db, uuid.UUID(str(current_user["sub"])), "referral_forwarded",
        "case", student_case.id, "Forwarded by Class Adviser to Guidance.",
    )
    db.commit()
    return _case_response(student_case, db)


@router.post("/{case_id}/guidance-review")
def guidance_review(
    case_id: uuid.UUID,
    data: GuidanceReviewRequest,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    if student_case.status not in {"forwarded_guidance", "under_guidance_review"}:
        raise HTTPException(status_code=409, detail="The Class Adviser has not forwarded this referral.")
    student_case.status = "under_guidance_review"
    student_case.guidance_id = uuid.UUID(str(current_user["sub"]))
    student_case.guidance_remarks = data.remarks
    audit(
        db, student_case.guidance_id, "guidance_review_recorded",
        "case", student_case.id, data.remarks,
    )
    notify(
        db, student_case.student_id, "guidance_review",
        "Guidance has reviewed your attendance referral.",
        "case", student_case.id,
    )
    notify(
        db, student_case.teacher_id, "guidance_review",
        f"Guidance reviewed the attendance referral for {student_case.absence_count} absences.",
        "case", student_case.id,
    )
    db.commit()
    return _case_response(student_case, db)


@router.post("/{case_id}/interventions")
def add_intervention(
    case_id: uuid.UUID,
    data: InterventionRequest,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    if student_case.status != "under_guidance_review":
        raise HTTPException(status_code=409, detail="Guidance must review the referral first.")
    level = db.query(InterventionLevel).filter(
        InterventionLevel.level == data.level,
        InterventionLevel.is_configured.is_(True),
    ).first()
    if level is None:
        raise HTTPException(
            status_code=409,
            detail=f"Intervention Level {data.level} has not been configured by the Administrator.",
        )
    item = InterventionRecord(
        case_id=student_case.id,
        level=data.level,
        activity=data.activity,
        outcome=data.outcome,
        conducted_by=uuid.UUID(str(current_user["sub"])),
    )
    student_case.intervention_level = data.level
    db.add(item)
    audit(
        db, uuid.UUID(str(current_user["sub"])), "intervention_updated",
        "case", student_case.id, f"level={data.level}; activity={data.activity}",
    )
    notify(
        db, student_case.student_id, "intervention_updated",
        f"Your case intervention has been updated to configured Level {data.level}.",
        "case", student_case.id,
    )
    if student_case.adviser_id:
        notify(
            db, student_case.adviser_id, "intervention_updated",
            f"Guidance updated the intervention for case {student_case.id}.",
            "case", student_case.id,
        )
    db.commit()
    return _case_response(student_case, db)


@router.post("/{case_id}/endorse")
def endorse_case(
    case_id: uuid.UUID,
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    if student_case.status != "under_guidance_review":
        raise HTTPException(status_code=409, detail="Guidance review is required before endorsement.")
    if db.query(InterventionRecord).filter(
        InterventionRecord.case_id == student_case.id
    ).count() == 0:
        raise HTTPException(status_code=409, detail="Document a guidance intervention before endorsement.")

    requests = db.query(DocumentRequest).filter(
        DocumentRequest.case_id == student_case.id,
        DocumentRequest.is_required.is_(True),
    ).all()
    for request in requests:
        submission = (
            db.query(DocumentSubmission)
            .filter(DocumentSubmission.request_id == request.id)
            .order_by(DocumentSubmission.version.desc())
            .first()
        )
        if submission is None or submission.status != "accepted":
            raise HTTPException(
                status_code=409,
                detail=f"Required document '{request.category}' has not been accepted by all required reviewers.",
            )
    student_case.status = "endorsed"
    student_case.guidance_endorsed_at = datetime.now(timezone.utc)
    notify(
        db, student_case.student_id, "guidance_endorsement",
        "Guidance endorsed your attendance case. Your Admission Slip is ready for processing.",
        "case", student_case.id,
    )
    if student_case.adviser_id:
        notify(
            db, student_case.adviser_id, "guidance_endorsement",
            f"Guidance endorsed case {student_case.id} for Admission Slip issuance.",
            "case", student_case.id,
        )
    audit(
        db, uuid.UUID(str(current_user["sub"])), "guidance_endorsed",
        "case", student_case.id, "Guidance endorsement completed.",
    )
    db.commit()
    return _case_response(student_case, db)


@router.post("/{case_id}/documents")
def request_document(
    case_id: uuid.UUID,
    data: DocumentRequestCreate,
    current_user: dict = Depends(require_role("adviser", "guidance")),
    db: Session = Depends(get_db),
):
    student_case = _case_by_id(db, case_id)
    _authorize_case(student_case, current_user, db)
    category = data.category.strip()
    if not category:
        raise HTTPException(status_code=422, detail="A document category is required.")
    if student_case.guidance_endorsed_at is not None:
        raise HTTPException(
            status_code=409,
            detail="Additional requirements cannot be added after Guidance endorsement.",
        )
    existing_request = db.query(DocumentRequest).filter(
        DocumentRequest.case_id == student_case.id,
        func.lower(DocumentRequest.category) == category.lower(),
    ).first()
    if existing_request is not None:
        raise HTTPException(
            status_code=409,
            detail=f"'{existing_request.category}' has already been requested for this case.",
        )
    request = DocumentRequest(
        case_id=student_case.id,
        student_id=student_case.student_id,
        category=category,
        due_date=data.due_date.date() if data.due_date else None,
        requires_guidance_review=data.requires_guidance_review,
        is_required=data.is_required,
        requested_by=uuid.UUID(str(current_user["sub"])),
    )
    db.add(request)
    notify(
        db, student_case.student_id, "document_requested",
        f"A {category} document was requested for your attendance case.",
        "case", student_case.id,
    )
    audit(
        db, uuid.UUID(str(current_user["sub"])), "document_requested",
        "case", student_case.id, category,
    )
    db.commit()
    db.refresh(request)
    return {
        "id": str(request.id),
        "case_id": str(request.case_id),
        "student_id": str(request.student_id),
        "category": request.category,
        "due_date": request.due_date.isoformat() if request.due_date else None,
        "requires_guidance_review": request.requires_guidance_review,
        "is_required": request.is_required,
    }


@router.get("/interventions")
def list_interventions(
    current_user: dict = Depends(require_role("guidance")),
    db: Session = Depends(get_db),
):
    records = (
        db.query(InterventionRecord)
        .order_by(InterventionRecord.created_at.desc())
        .limit(500)
        .all()
    )
    return [
        {
            "id": str(item.id),
            "case_id": str(item.case_id),
            "level": item.level,
            "activity": item.activity,
            "outcome": item.outcome,
            "conducted_by": str(item.conducted_by),
            "created_at": item.created_at.isoformat(),
        }
        for item in records
    ]


@router.get("/intervention-levels")
def list_intervention_levels(
    current_user: dict = Depends(require_role("guidance", "admin", "registrar")),
    db: Session = Depends(get_db),
):
    levels = db.query(InterventionLevel).order_by(InterventionLevel.level).all()
    return [
        {
            "level": item.level,
            "name": item.name,
            "description": item.description,
            "criteria": item.criteria,
            "responsible_personnel": item.responsible_personnel,
            "required_activities": item.required_activities,
            "required_documents": item.required_documents,
            "follow_up_schedule": item.follow_up_schedule,
            "completion_requirements": item.completion_requirements,
            "escalation_conditions": item.escalation_conditions,
            "is_configured": item.is_configured,
        }
        for item in levels
    ]


@router.put("/intervention-levels/{level_number}")
def configure_intervention_level(
    level_number: int,
    data: LevelConfiguration,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    if level_number < 1 or level_number > 4:
        raise HTTPException(status_code=422, detail="Intervention level must be between 1 and 4.")
    level = db.query(InterventionLevel).filter(InterventionLevel.level == level_number).first()
    if level is None:
        level = InterventionLevel(level=level_number, **data.model_dump(), is_configured=True)
        db.add(level)
    else:
        for field, value in data.model_dump().items():
            setattr(level, field, value)
        level.is_configured = True
    audit(
        db, uuid.UUID(str(current_user["sub"])), "intervention_level_configured",
        "intervention_level", level_number, data.name,
    )
    db.commit()
    return {"level": level_number, **data.model_dump(), "is_configured": True}


@router.get("/adviser-assignments")
def list_adviser_assignments(
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    assignments = (
        db.query(AdviserAssignment, ClassSection, User)
        .join(ClassSection, ClassSection.id == AdviserAssignment.class_section_id)
        .join(User, User.id == AdviserAssignment.adviser_id)
        .order_by(ClassSection.name, User.last_name, User.first_name)
        .all()
    )
    classes = db.query(ClassSection).order_by(ClassSection.name).all()
    advisers = (
        db.query(User)
        .filter(User.role == "adviser", User.is_active.is_(True))
        .order_by(User.last_name, User.first_name)
        .all()
    )
    return {
        "classes": [
            {"id": str(item.id), "name": item.name}
            for item in classes
        ],
        "advisers": [
            {
                "id": str(item.id),
                "name": f"{item.honorific + ' ' if item.honorific else ''}{item.first_name} {item.last_name}",
                "account_id": item.account_id,
            }
            for item in advisers
        ],
        "assignments": [
            {
                "id": str(assignment.id),
                "class_section_id": str(section.id),
                "class_name": section.name,
                "adviser_id": str(adviser.id),
                "adviser_name": f"{adviser.honorific + ' ' if adviser.honorific else ''}{adviser.first_name} {adviser.last_name}",
            }
            for assignment, section, adviser in assignments
        ],
    }


@router.post("/adviser-assignments", status_code=status.HTTP_201_CREATED)
def create_adviser_assignment(
    data: AdviserAssignmentCreate,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    class_section = db.query(ClassSection).filter(
        ClassSection.id == data.class_section_id
    ).first()
    if class_section is None:
        raise HTTPException(status_code=404, detail="Class section not found.")
    adviser = db.query(User).filter(
        User.id == data.adviser_id,
        User.role == "adviser",
        User.is_active.is_(True),
    ).first()
    if adviser is None:
        raise HTTPException(status_code=404, detail="Active adviser account not found.")
    if db.query(AdviserAssignment).filter(
        AdviserAssignment.class_section_id == class_section.id,
        AdviserAssignment.adviser_id == adviser.id,
    ).first():
        raise HTTPException(status_code=409, detail="This adviser is already assigned to the class.")

    assignment = AdviserAssignment(
        adviser_id=adviser.id,
        class_section_id=class_section.id,
    )
    db.add(assignment)
    db.flush()
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "adviser_assignment_created",
        "adviser_assignment",
        assignment.id,
        f"class={class_section.name}; adviser={adviser.account_id}",
    )
    db.commit()
    db.refresh(assignment)
    return {
        "id": str(assignment.id),
        "class_section_id": str(class_section.id),
        "class_name": class_section.name,
        "adviser_id": str(adviser.id),
        "adviser_name": f"{adviser.honorific + ' ' if adviser.honorific else ''}{adviser.first_name} {adviser.last_name}",
    }


@router.delete("/adviser-assignments/{assignment_id}")
def delete_adviser_assignment(
    assignment_id: uuid.UUID,
    current_user: dict = Depends(require_role("admin", "registrar")),
    db: Session = Depends(get_db),
):
    assignment = db.query(AdviserAssignment).filter(
        AdviserAssignment.id == assignment_id
    ).first()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Adviser assignment not found.")
    audit(
        db,
        uuid.UUID(str(current_user["sub"])),
        "adviser_assignment_removed",
        "adviser_assignment",
        assignment.id,
    )
    db.delete(assignment)
    db.commit()
    return {"id": str(assignment_id), "removed": True}
