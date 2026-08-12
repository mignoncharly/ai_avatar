from fastapi import APIRouter

from app.api.public import scripts

public_router = APIRouter(prefix="/public")
public_router.include_router(scripts.router)
