from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger
from sqlalchemy import func, select

from app.adapters import ADAPTER_CLASSES
from app.compliance import RobotsChecker
from app.config import get_settings
from app.db import SessionLocal, init_db
from app.models.orm import Event, Resource, VersionFamily
from app.models.resource import ResourceItem
from app.services.ingest import ingest_items, ingest_source, seed_snapshots
from app.source_meta import SOURCE_CATALOG


def configure_logging(level: str = "INFO") -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    )


def cmd_init_db(_args: argparse.Namespace) -> int:
    init_db()
    print("数据库表已创建。")
    return 0


def cmd_seed(args: argparse.Namespace) -> int:
    init_db()
    settings = get_settings()
    directory = Path(args.directory) if args.directory else None
    with SessionLocal() as session:
        stats = seed_snapshots(session, settings, directory)
    print(json.dumps(stats.as_dict(), ensure_ascii=False, indent=2))
    return 0 if stats.failed == 0 else 1


def cmd_stats(_args: argparse.Namespace) -> int:
    settings = get_settings()
    init_db()
    with SessionLocal() as session:
        total = session.scalar(select(func.count(Resource.id))) or 0
        families = session.scalar(select(func.count(VersionFamily.id))) or 0
        primaries = session.scalar(
            select(func.count(Resource.id)).where(Resource.is_primary.is_(True))
        ) or 0
        rows = session.execute(
            select(Resource.source, func.count(Resource.id)).group_by(Resource.source)
        ).all()
        events = session.scalar(select(func.count(Event.id))) or 0
    print(
        json.dumps(
            {
                "database": settings.database_url,
                "resources": total,
                "families": families,
                "primary_resources": primaries,
                "sources": {source: count for source, count in rows},
                "events": events,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    init_db()
    settings = get_settings()
    names = [cls.name for cls in ADAPTER_CLASSES] if args.source == "all" else [args.source]
    if any(name not in SOURCE_CATALOG for name in names):
        print(f"未知数据源：{[name for name in names if name not in SOURCE_CATALOG]}")
        return 2

    async def run() -> int:
        aggregate = {
            "fetched": 0,
            "created": 0,
            "updated": 0,
            "failed": 0,
            "families_created": 0,
            "families_merged": 0,
            "failed_sources": [],
            "cache_hits": 0,
        }
        for name in names:
            with SessionLocal() as session:
                try:
                    stats, cache_hit = await ingest_source(
                        session,
                        name,
                        args.query,
                        args.limit,
                        settings,
                        use_cache=not args.no_cache,
                    )
                    aggregate["fetched"] += stats.fetched
                    aggregate["created"] += stats.created
                    aggregate["updated"] += stats.updated
                    aggregate["failed"] += stats.failed
                    aggregate["families_created"] += stats.families_created
                    aggregate["families_merged"] += stats.families_merged
                    aggregate["cache_hits"] += int(cache_hit)
                    print(
                        f"[{name}] fetched={stats.fetched} created={stats.created} "
                        f"updated={stats.updated} failed={stats.failed} cache_hit={cache_hit}"
                    )
                except Exception as exc:
                    aggregate["failed_sources"].append(name)
                    logger.exception(f"[{name}] 采集失败，已跳过：{exc!r}")
        print(json.dumps(aggregate, ensure_ascii=False, indent=2))
        return 0 if not aggregate["failed_sources"] else 1

    return asyncio.run(run())


def cmd_snapshot(args: argparse.Namespace) -> int:
    settings = get_settings()
    names = [cls.name for cls in ADAPTER_CLASSES] if args.source == "all" else [args.source]

    async def run() -> int:
        from app.adapters import get_adapter

        output_dir = Path(args.out_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        for name in names:
            adapter = get_adapter(name, settings)
            try:
                items = await adapter.fetch(args.query, args.limit)
            except Exception as exc:
                logger.exception(f"[{name}] 快照采集失败：{exc!r}")
                return 1
            payload = {
                "source": name,
                "query": args.query,
                "limit": args.limit,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "items": [item.model_dump(mode="json") for item in items],
            }
            path = output_dir / f"{name}.json"
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{name}: {len(items)} 条 -> {path}")
        return 0

    return asyncio.run(run())


def cmd_check_robots(args: argparse.Namespace) -> int:
    checker = RobotsChecker(get_settings())
    allowed = asyncio.run(checker.allowed(args.url))
    print(
        json.dumps(
            {"url": args.url, "allowed": allowed, "user_agent": checker.user_agent},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="邮知源后端命令行工具",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    init_parser = sub.add_parser("init-db", help="创建数据库表")
    init_parser.set_defaults(func=cmd_init_db)

    seed_parser = sub.add_parser("seed", help="导入本地快照")
    seed_parser.add_argument("--directory", help="自定义快照目录")
    seed_parser.set_defaults(func=cmd_seed)

    stats_parser = sub.add_parser("stats", help="查看数据库概览")
    stats_parser.set_defaults(func=cmd_stats)

    ingest_parser = sub.add_parser("ingest", help="从公开数据源采集")
    ingest_parser.add_argument("--source", default="all", help="数据源名或 all")
    ingest_parser.add_argument("--query", default="information retrieval")
    ingest_parser.add_argument("--limit", type=int, default=20)
    ingest_parser.add_argument("--no-cache", action="store_true")
    ingest_parser.set_defaults(func=cmd_ingest)

    snapshot_parser = sub.add_parser("snapshot", help="抓取一个数据源并保存 JSON 快照")
    snapshot_parser.add_argument("--source", default="openalex")
    snapshot_parser.add_argument("--query", default="information retrieval")
    snapshot_parser.add_argument("--limit", type=int, default=20)
    snapshot_parser.add_argument("--out-dir", default="app/data/snapshots")
    snapshot_parser.set_defaults(func=cmd_snapshot)

    robots_parser = sub.add_parser("check-robots", help="检查一个 URL 是否被 robots.txt 允许")
    robots_parser.add_argument("--url", required=True)
    robots_parser.set_defaults(func=cmd_check_robots)
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging(get_settings().log_level)
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

