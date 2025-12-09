from fastapi import APIRouter

from app.api.routes import auth, profiles, connections, messaging, memberships

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(profiles.router, prefix="/profiles", tags=["profiles"])
api_router.include_router(connections.router, prefix="/connections", tags=["connections"])
api_router.include_router(messaging.router, prefix="/messages", tags=["messages"])
api_router.include_router(memberships.router, prefix="/memberships", tags=["memberships"])
