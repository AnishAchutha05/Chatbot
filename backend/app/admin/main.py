"""Private admin backend entry point (separate from public student API).

This FastAPI application is intended to run locally/privately on a separate
origin and port. It is never mounted in the public student backend or exposed
through the public Student Portal deployment.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.admin.assignments import router as admin_assignments_router
from app.admin.attendance import router as admin_attendance_router
from app.admin.audit_logs import router as admin_audit_logs_router
from app.admin.auth_routes import router as admin_auth_router
from app.admin.dashboard import router as admin_dashboard_router
from app.admin.meta import router as admin_meta_router
from app.admin.password_resets import router as admin_password_resets_router
from app.admin.students import router as admin_students_router
from app.admin.subjects import router as admin_subjects_router
from app.admin.syllabus import router as admin_syllabus_router
from app.api.v1.endpoints.health import router as health_router
from app.core.config import settings

logger = logging.getLogger(__name__)

app = FastAPI(
    title=f"{settings.app_name} (Private Admin)",
    version="1.0.0",
    description="Private admin backend for academic data management. Local/private deployment only.",
)

# Separate, explicit CORS origin allow-list for the private Admin Portal.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.admin_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", settings.csrf_header_name],
)

app.include_router(health_router)
app.include_router(admin_auth_router)
app.include_router(admin_meta_router)
app.include_router(admin_dashboard_router)
app.include_router(admin_students_router)
app.include_router(admin_subjects_router)
app.include_router(admin_attendance_router)
app.include_router(admin_assignments_router)
app.include_router(admin_syllabus_router)
app.include_router(admin_password_resets_router)
app.include_router(admin_audit_logs_router)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": detail},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation error.",
            "errors": [
                {
                    "field": ".".join(str(loc) for loc in err.get("loc", []) if loc != "body"),
                    "message": err.get("msg", "Invalid value."),
                }
                for err in exc.errors()
            ],
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled admin server error")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )
