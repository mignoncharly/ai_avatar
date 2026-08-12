from fastapi import APIRouter

from app.api.public.router import public_router
from app.api.routes import api_keys, auth, avatar_capture_sessions, avatars, billing, dashboard, datasets, health, history, internal, jobs, scripts, security, storage, teams, templates, users, videos, webhooks

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(dashboard.router)
api_router.include_router(datasets.router)
api_router.include_router(avatar_capture_sessions.router)
api_router.include_router(avatars.router)
api_router.include_router(videos.router)
api_router.include_router(scripts.router)
api_router.include_router(templates.router)
api_router.include_router(teams.router)
api_router.include_router(webhooks.router)
api_router.include_router(api_keys.router)
api_router.include_router(jobs.router)
api_router.include_router(history.router)
api_router.include_router(billing.router)
api_router.include_router(security.router)
api_router.include_router(storage.router)
api_router.include_router(internal.router)
api_router.include_router(health.router, tags=["health"])
api_router.include_router(public_router)
