"""Private student document submission, review, and retrieval."""

from __future__ import annotations

import uuid
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.middleware.auth import get_current_user, require_role
from app.models.user import User
from app.models.workflow import (
    AdviserAssignment,
    DocumentRequest,
    DocumentReview,
    DocumentSubmission,
    PrincipalEscalation,
    StudentCase,
)
from app.services.workflow import audit, notify
from app.storage import PrivateStorageError, load_private_file, store_private_file

router = APIRouter(prefix="/documents", tags=["Student Documents"])
PRIVATE_DOCUMENT_ROOT = Path(__file__).resolve().parents[2] / "private_documents"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


class DocumentReviewRequest(BaseModel):
    decision: str = Field(pattern="^(accepted|rejected|resubmission_required)$")
    remarks: str = Field(default="", max_length=4000)


def _submission_access(submission: DocumentSubmission, current_user: dict, db: Session) -> None:
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    if role == "student" and submission.student_id == actor_id:
        return
    student_case = db.query(StudentCase).filter(StudentCase.id == submission.case_id).first()
    if student_case is None:
        raise HTTPException(status_code=404, detail="Student case not found.")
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
    if role == "registrar" and student_case.guidance_endorsed_at is not None:
        return
    raise HTTPException(status_code=403, detail="This document is outside your authorized scope.")


def _submission_data(submission: DocumentSubmission, request: DocumentRequest, db: Session) -> dict:
    reviews = (
        db.query(DocumentReview)
        .filter(DocumentReview.submission_id == submission.id)
        .order_by(DocumentReview.reviewed_at.asc())
        .all()
    )
    return {
        "id": str(submission.id),
        "request_id": str(request.id),
        "case_id": str(submission.case_id),
        "student_id": str(submission.student_id),
        "category": request.category,
        "original_filename": submission.original_filename,
        "version": submission.version,
        "status": submission.status,
        "uploaded_at": submission.uploaded_at.isoformat(),
        "due_date": request.due_date.isoformat() if request.due_date else None,
        "reviews": [
            {
                "stage": item.stage,
                "decision": item.decision,
                "reviewer_id": str(item.reviewer_id),
                "remarks": item.remarks,
                "reviewed_at": item.reviewed_at.isoformat(),
            }
            for item in reviews
        ],
    }


@router.get("/")
def list_document_requests(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = current_user.get("role")
    actor_id = uuid.UUID(str(current_user["sub"]))
    query = db.query(DocumentRequest)
    if role == "student":
        query = query.filter(DocumentRequest.student_id == actor_id)
    elif role == "adviser":
        query = query.join(StudentCase, StudentCase.id == DocumentRequest.case_id).filter(
            StudentCase.adviser_id == actor_id
        )
    elif role == "teacher":
        query = query.join(StudentCase, StudentCase.id == DocumentRequest.case_id).filter(
            StudentCase.teacher_id == actor_id
        )
    elif role == "guidance":
        query = query.join(StudentCase, StudentCase.id == DocumentRequest.case_id).filter(
            StudentCase.status.in_(
                ["forwarded_guidance", "under_guidance_review", "endorsed"]
            )
        )
    else:
        raise HTTPException(status_code=403, detail="Document access is not available for this role.")

    requests = query.order_by(DocumentRequest.created_at.desc()).limit(500).all()
    result = []
    for request in requests:
        latest = (
            db.query(DocumentSubmission)
            .filter(DocumentSubmission.request_id == request.id)
            .order_by(DocumentSubmission.version.desc())
            .first()
        )
        result.append(
            {
                "id": str(request.id),
                "case_id": str(request.case_id),
                "student_id": str(request.student_id),
                "category": request.category,
                "due_date": request.due_date.isoformat() if request.due_date else None,
                "requires_guidance_review": request.requires_guidance_review,
                "is_required": request.is_required,
                "submission": _submission_data(latest, request, db) if latest else None,
            }
        )
    return result


@router.post("/{request_id}/submissions")
async def upload_document(
    request_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: dict = Depends(require_role("student")),
    db: Session = Depends(get_db),
):
    request = db.query(DocumentRequest).filter(
        DocumentRequest.id == request_id,
        DocumentRequest.student_id == uuid.UUID(str(current_user["sub"])),
    ).first()
    if request is None:
        raise HTTPException(status_code=404, detail="Document request not found.")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Upload a PDF, JPG, or PNG file.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded document is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Document exceeds the 10 MB upload limit.")
    if suffix == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid PDF.")
    if suffix in {".jpg", ".jpeg"} and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid JPEG image.")
    if suffix == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid PNG image.")

    latest = (
        db.query(DocumentSubmission)
        .filter(DocumentSubmission.request_id == request.id)
        .order_by(DocumentSubmission.version.desc())
        .first()
    )
    version = latest.version + 1 if latest else 1
    filename = f"{uuid.uuid4().hex}{suffix}"
    storage_path = f"documents/{request.student_id}/{request.id}/{filename}"
    content_type = guess_type(filename)[0] or "application/octet-stream"
    try:
        store_private_file(PRIVATE_DOCUMENT_ROOT, storage_path, content, content_type)
    except PrivateStorageError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    submission = DocumentSubmission(
        request_id=request.id,
        case_id=request.case_id,
        student_id=request.student_id,
        original_filename=Path(file.filename or f"document{suffix}").name[:255],
        storage_path=storage_path,
        version=version,
        status="adviser_review",
    )
    db.add(submission)
    db.flush()
    student_case = db.query(StudentCase).filter(StudentCase.id == request.case_id).first()
    if student_case:
        notify(
            db, student_case.adviser_id, "document_uploaded",
            f"A student uploaded {request.category} for adviser review.",
            "document_submission", submission.id,
        )
        audit(
            db, request.student_id, "document_uploaded",
            "document_submission", submission.id, f"category={request.category}; version={version}",
        )
    db.commit()
    db.refresh(submission)
    return _submission_data(submission, request, db)


@router.get("/submissions/{submission_id}")
def get_submission(
    submission_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    submission = db.query(DocumentSubmission).filter(
        DocumentSubmission.id == submission_id
    ).first()
    if submission is None:
        raise HTTPException(status_code=404, detail="Document submission not found.")
    _submission_access(submission, current_user, db)
    request = db.query(DocumentRequest).filter(
        DocumentRequest.id == submission.request_id
    ).first()
    return _submission_data(submission, request, db)


@router.get("/submissions/{submission_id}/download")
def download_submission(
    submission_id: uuid.UUID,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    submission = db.query(DocumentSubmission).filter(
        DocumentSubmission.id == submission_id
    ).first()
    if submission is None:
        raise HTTPException(status_code=404, detail="Document submission not found.")
    _submission_access(submission, current_user, db)
    try:
        content = load_private_file(PRIVATE_DOCUMENT_ROOT, submission.storage_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Stored document is unavailable.") from exc
    except (PrivateStorageError, ValueError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    content_type = guess_type(submission.original_filename)[0] or "application/octet-stream"
    filename = quote(Path(submission.original_filename).name, safe="")
    return Response(
        content=content,
        media_type=content_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@router.post("/submissions/{submission_id}/review")
def review_submission(
    submission_id: uuid.UUID,
    data: DocumentReviewRequest,
    current_user: dict = Depends(require_role("adviser", "guidance")),
    db: Session = Depends(get_db),
):
    submission = db.query(DocumentSubmission).filter(
        DocumentSubmission.id == submission_id
    ).first()
    if submission is None:
        raise HTTPException(status_code=404, detail="Document submission not found.")
    _submission_access(submission, current_user, db)
    request = db.query(DocumentRequest).filter(
        DocumentRequest.id == submission.request_id
    ).first()
    role = current_user.get("role")
    if role == "adviser":
        if submission.status not in {"adviser_review", "resubmission_required"}:
            raise HTTPException(status_code=409, detail="This submission is not awaiting adviser review.")
        stage = "adviser"
        next_status = (
            "guidance_review"
            if data.decision == "accepted" and request.requires_guidance_review
            else "accepted" if data.decision == "accepted"
            else "resubmission_required" if data.decision in {"rejected", "resubmission_required"}
            else "rejected"
        )
    else:
        if not request.requires_guidance_review or submission.status != "guidance_review":
            raise HTTPException(status_code=409, detail="This submission is not awaiting Guidance review.")
        adviser_acceptance = db.query(DocumentReview).filter(
            DocumentReview.submission_id == submission.id,
            DocumentReview.stage == "adviser",
            DocumentReview.decision == "accepted",
        ).first()
        if adviser_acceptance is None:
            raise HTTPException(status_code=409, detail="Adviser acceptance is required before Guidance review.")
        stage = "guidance"
        next_status = (
            "accepted" if data.decision == "accepted"
            else "resubmission_required" if data.decision in {"rejected", "resubmission_required"}
            else "rejected"
        )

    review = DocumentReview(
        submission_id=submission.id,
        stage=stage,
        decision=data.decision,
        reviewer_id=uuid.UUID(str(current_user["sub"])),
        remarks=data.remarks,
    )
    submission.status = next_status
    db.add(review)
    notify(
        db, submission.student_id, "document_reviewed",
        f"Your {request.category} document was {data.decision.replace('_', ' ')} by {stage}.",
        "document_submission", submission.id,
    )
    audit(
        db, uuid.UUID(str(current_user["sub"])), "document_reviewed",
        "document_submission", submission.id,
        f"stage={stage}; decision={data.decision}; remarks={data.remarks}",
    )
    db.commit()
    db.refresh(submission)
    return _submission_data(submission, request, db)
