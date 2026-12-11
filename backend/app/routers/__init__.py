"""Router registry – imports all routers and exposes them as a list."""

from __future__ import annotations

from app.routers.academics import router as academics_router
from app.routers.admission_slips import router as admission_slips_router
from app.routers.appointments import router as appointments_router
from app.routers.attendance import router as attendance_router
from app.routers.audit_logs import router as audit_logs_router
from app.routers.auth import router as auth_router
from app.routers.cases import router as cases_router
from app.routers.documents import router as documents_router
from app.routers.escalations import router as escalations_router
from app.routers.notifications import router as notifications_router
from app.routers.reports import router as reports_router
from app.routers.users import router as users_router

all_routers = [
    auth_router,
    users_router,
    academics_router,
    attendance_router,
    cases_router,
    documents_router,
    escalations_router,
    appointments_router,
    admission_slips_router,
    notifications_router,
    reports_router,
    audit_logs_router,
]
