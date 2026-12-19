"""Fetch public metadata from every adapter and write offline demo snapshots.

Usage:
    python scripts/build_snapshots.py
    python scripts/build_snapshots.py --source openalex

This does not scrape article/course pages; it only calls the documented public
APIs and stores metadata plus short summaries for offline demonstrations.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from loguru import logger


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.adapters import ADAPTER_CLASSES, get_adapter  # noqa: E402
from app.config import get_settings  # noqa: E402


SNAPSHOT_PLAN: dict[str, dict] = {
    "openalex": {
        "queries": ["information retrieval", "machine learning", "python", "attention is all you need"],
        "limit": 10,
    },
    "arxiv": {
        "queries": ["information retrieval", "machine learning", "python", "attention is all you need"],
        "limit": 10,
    },
    "crossref": {"queries": ["information retrieval", "machine learning", "python"], "limit": 10},
    "doaj": {"queries": ["information retrieval", "machine learning", "python"], "limit": 10},
    "github": {"queries": ["algorithm contest", "machine learning", "python course"], "limit": 10},
    "codeforces": {"queries": [""], "limit": 24},
    "devpost": {"queries": [""], "limit": 24},
    "mit_ocw": {"queries": ["computer science", "python", "data structures"], "limit": 10},
    "wikiversity": {"queries": ["computer science", "python", "data structures"], "limit": 10},
}


def configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level="INFO",
        colorize=False,
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | {message}",
    )


async def fetch_source(name: str, settings) -> tuple[str, list[dict]]:
    adapter = get_adapter(name, settings)
    plan = SNAPSHOT_PLAN[name]
    merged: dict[str, dict] = {}
    queries: list[str] = plan["queries"]
    for query in queries:
        try:
            items = await adapter.fetch(query, int(plan["limit"]))
            for item in items:
                data = item.model_dump(mode="json")
                merged.setdefault(item.source_id, data)
            logger.info(f"[{name}] {query!r}: {len(items)} 条")
        except Exception as exc:
            logger.warning(f"[{name}] {query!r} 采集失败：{exc!r}")
    return name, list(merged.values())


async def main_async(sources: list[str], out_dir: Path) -> int:
    settings = get_settings()
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks = [fetch_source(name, settings) for name in sources]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    failed = 0
    for name, result in zip(sources, results):
        if isinstance(result, BaseException):
            logger.error(f"[{name}] 快照失败：{result!r}")
            failed += 1
            continue
        _, items = result
        payload = {
            "source": name,
            "queries": SNAPSHOT_PLAN[name]["queries"],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "count": len(items),
            "items": items,
        }
        path = out_dir / f"{name}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"[{name}] 写入快照 {path.name}，{len(items)} 条")
        if not items:
            failed += 1
    print(f"快照构建完成：{len(sources)} 个源，失败/空 {failed} 个，输出目录 {out_dir}")
    return 0 if failed == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="all", help="数据源名或 all")
    parser.add_argument("--out-dir", default=str(BACKEND_DIR / "app" / "data" / "snapshots"))
    args = parser.parse_args()
    configure_logging()
    names = [cls.name for cls in ADAPTER_CLASSES] if args.source == "all" else [args.source]
    return asyncio.run(main_async(names, Path(args.out_dir)))


if __name__ == "__main__":
    raise SystemExit(main())
