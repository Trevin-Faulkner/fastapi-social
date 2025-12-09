import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.media_dir, exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title=settings.project_name, lifespan=lifespan)

allowed_origins = [str(origin) for origin in settings.backend_cors_origins] or ["*"]
# When allowing all origins, CORS spec requires allow_credentials=False; if you need credentials, list explicit origins.
allow_credentials = False if "*" in allowed_origins else True

app.add_middleware(
    CORSMiddleware,
    # allow_origins=allowed_origins if "*" not in allowed_origins else [],
    # allow_origin_regex=".*" if "*" in allowed_origins else None,
    allow_origins=["*"],
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)

app.mount(settings.media_base_url, StaticFiles(directory=settings.media_dir), name="media")
