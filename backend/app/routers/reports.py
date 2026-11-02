"""Reports router for generating attendance and intervention reports."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.middleware.auth import require_role

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/attendance")
async def attendance_report(
    current_user: dict = Depends(
        require_role("registrar", "principal", "admin", "adviser", "teacher"),
    ),
):
    """Generate an official attendance report or DepEd SF2 export.

    Authorized for Registrar, Principal, Administrator, and Faculty.
    """
    return {
        "report_type": "DepEd School Form 2 (SF2)",
        "generated_by": current_user.get("sub"),
        "role": current_user.get("role"),
    }


@router.get("/interventions")
async def intervention_report(
    current_user: dict = Depends(
        require_role("guidance", "principal"),
    ),
):
    """Generate early intervention and drop-out prevention summaries.

    Exclusively authorized for Guidance Personnel and the School Principal.
    Administrators do not receive confidential intervention summaries.
    """
    return {
        "report_type": "Institutional Early Intervention Summary",
        "generated_by": current_user.get("sub"),
        "role": current_user.get("role"),
    }
