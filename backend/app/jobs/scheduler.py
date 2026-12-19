from __future__ import annotations

from zoneinfo import ZoneInfo

from loguru import logger

from app.adapters import ADAPTER_CLASSES
from app.config import Settings
from app.db import SessionLocal
from app.services.ingest import ingest_source


SCHEDULE_QUERIES = {
    "openalex": "information retrieval",
    "arxiv": "information retrieval",
    "crossref": "information retrieval",
    "doaj": "open access",
    "github": "algorithm contest",
    "codeforces": "",
    "devpost": "",
    "mit_ocw": "computer science",
    "wikiversity": "computer science",
}

_scheduler = None


async def refresh_all_sources() -> None:
    settings = Settings()
    session = SessionLocal()
    try:
        for cls in ADAPTER_CLASSES:
            name = cls.name
            query = SCHEDULE_QUERIES.get(name, "")
            try:
                stats, _ = await ingest_source(session, name, query, 20, settings)
                logger.info(
                    f"定时采集完成 [{name}]：新增 {stats.created}，更新 {stats.updated}，失败 {stats.failed}"
                )
            except Exception as exc:
                session.rollback()
                logger.warning(f"定时采集失败 [{name}]，已隔离：{exc!r}")
    finally:
        session.close()


def start_scheduler(settings: Settings) -> None:
    global _scheduler
    if _scheduler is not None:
        return
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger

        scheduler = AsyncIOScheduler(timezone=ZoneInfo("Asia/Shanghai"))
        scheduler.add_job(
            refresh_all_sources,
            trigger=CronTrigger(hour=settings.scheduler_hour, minute=0, timezone=ZoneInfo("Asia/Shanghai")),
            id="refresh_all_sources",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        scheduler.start()
        _scheduler = scheduler
        logger.info(f"定时采集已启用：每天 {settings.scheduler_hour}:00（Asia/Shanghai）")
    except Exception as exc:
        logger.warning(f"定时任务启动失败：{exc!r}")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        try:
            _scheduler.shutdown(wait=False)
        except Exception:
            pass
        _scheduler = None

