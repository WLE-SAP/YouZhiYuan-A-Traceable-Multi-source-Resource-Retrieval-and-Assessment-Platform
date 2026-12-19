from __future__ import annotations

import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from sqlalchemy import func, select

from app import __version__
from app.api.routes import compat_router, router
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.jobs.scheduler import start_scheduler, stop_scheduler
from app.models.orm import Resource
from app.services.ingest import seed_if_empty


def configure_logging(level: str = "INFO") -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        colorize=False,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    if settings.auto_create_tables:
        init_db()
    if settings.auto_seed:
        session = SessionLocal()
        try:
            stats = seed_if_empty(session, settings)
            if stats.fetched:
                logger.info(
                    f"演示快照已载入：{stats.fetched} 条，新增 {stats.created}，合并版本族 {stats.families_merged} 次"
                )
        finally:
            session.close()
    if settings.enable_scheduler:
        start_scheduler(settings)
    try:
        yield
    finally:
        stop_scheduler()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    application = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            "面向学习与科研的可溯源多源资源检索与评估平台。"
            "系统只索引公开元数据与摘要，不判定内容真伪，所有结果均保留原始链接。"
        ),
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        contact={"name": "刘佳东、田久康", "email": settings.contact_email},
        license_info={"name": "仅用于课程学习与科研原型演示"},
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.include_router(router, prefix=settings.api_prefix)
    application.include_router(compat_router)

    @application.get("/", tags=["meta"])
    def root() -> dict:
        return {
            "name": settings.app_name,
            "version": __version__,
            "description": "可溯源的多源资源检索与评估平台",
            "docs": "/docs",
            "api": settings.api_prefix,
            "legacy_search": "/search",
        }

    @application.get("/api/ping", tags=["meta"])
    def ping() -> dict:
        return {"pong": True}

    return application


app = create_app()

