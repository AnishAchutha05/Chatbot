"""Versioned API router (v1)."""

from fastapi import APIRouter

from app.api.v1.endpoints import assignments, attendance, auth, chat, students, subjects, syllabus

api_v1_router = APIRouter()

api_v1_router.include_router(auth.router)
api_v1_router.include_router(students.router)
api_v1_router.include_router(attendance.router)
api_v1_router.include_router(subjects.router)
api_v1_router.include_router(assignments.router)
api_v1_router.include_router(syllabus.router)
api_v1_router.include_router(chat.router)
