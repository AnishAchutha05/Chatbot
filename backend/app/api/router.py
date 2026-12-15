from fastapi import APIRouter

from app.api.routes import chat, conversations, faqs, health, providers, settings

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(providers.router, tags=["providers"])
api_router.include_router(settings.router, tags=["settings"])
api_router.include_router(chat.router, tags=["chat"])
api_router.include_router(conversations.router, tags=["conversations"])
api_router.include_router(faqs.router, tags=["faqs"])
