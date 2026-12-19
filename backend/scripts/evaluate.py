"""Evaluate relevance, trust and hybrid ranking on a label CSV.

Expected CSV columns: id,title,source,kind,published_at,summary_excerpt,label,notes,labeler
label: 2=优质, 1=一般, 0=低质.  P@10 uses label>=1 as "good".

Run after seeding and after make_labels.py:
    python scripts/evaluate.py --labels ../docs/label-set/demo_silver_labels.csv \
        --report ../docs/reports/evaluation-report.md --calibrate
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import sys
from datetime import date
from pathlib import Path
from statistics import mean
from typing import Any


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models.orm import Resource  # noqa: E402
from app.scoring.score import (  # noqa: E402
    load_scoring_config,
)
from app.services.search import search_resources  # noqa: E402


EVAL_QUERIES: list[tuple[str, str]] = [
    ("information retrieval", "paper"),
    ("machine learning", "paper"),
    ("python", "paper"),
    ("computer science", "course"),
    ("python", "course"),
    ("data structures", "course"),
    ("algorithm contest", "contest"),
    ("machine learning", "contest"),
    ("hackathon", "contest"),
]

DIMENSIONS = ["authority", "freshness", "completeness", "availability"]


def load_labels(path: Path) -> tuple[dict[int, int], list[str], dict[str, int]]:
    labels: dict[int, int] = {}
    labelers: list[str] = []
    distribution = {"2": 0, "1": 0, "0": 0, "blank": 0}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            raw = (row.get("label") or "").strip()
            if not raw:
                distribution["blank"] += 1
                continue
            try:
                label_value = int(raw)
            except ValueError:
                distribution["blank"] += 1
                continue
            if label_value not in (0, 1, 2):
                continue
            try:
                resource_id = int(row["id"])
            except (KeyError, TypeError, ValueError):
                continue
            labels[resource_id] = label_value
            distribution[str(label_value)] += 1
            labeler = (row.get("labeler") or "").strip()
            if labeler:
                labelers.append(labeler)
    return labels, sorted(set(labelers)), distribution


def label_map_for_primaries(session, labels: dict[int, int]) -> dict[int, int]:
    """Map labels on any family member to the family's primary id."""
    result: dict[int, int] = {}
    for resource_id, label_value in labels.items():
        resource = session.get(Resource, resource_id)
        if resource is None:
            continue
        primary_id = resource.id
        if resource.family_id is not None:
            primary = session.scalar(
                select(Resource).where(
                    Resource.family_id == resource.family_id,
                    Resource.is_primary.is_(True),
                )
            )
            if primary is not None:
                primary_id = primary.id
        result[primary_id] = max(result.get(primary_id, 0), label_value)
    return result


def collect_candidates(
    session,
    settings,
    query: str,
    kind: str,
    labels: dict[int, int],
) -> list[dict[str, Any]]:
    seen: dict[int, dict[str, Any]] = {}
    for sort in ("relevance", "trust"):
        response = search_resources(
            session,
            settings,
            query=query,
            kind=kind,
            sort=sort,
            limit=50,
            offset=0,
        )
        for item in response["items"]:
            if item["id"] not in labels:
                continue
            if item["id"] not in seen:
                seen[item["id"]] = {
                    "id": item["id"],
                    "label": labels[item["id"]],
                    "relevance": float(item["score"]["relevance"]),
                    "dimensions": {
                        dimension: float(item["score"][dimension]) for dimension in DIMENSIONS
                    },
                }
    return list(seen.values())


def normalise_weights(weights: dict[str, float]) -> dict[str, float]:
    total = sum(max(0.0, value) for value in weights.values())
    if total <= 0:
        return {dimension: 0.25 for dimension in DIMENSIONS}
    return {dimension: max(0.0, weights[dimension]) / total for dimension in DIMENSIONS}


def trust_from_dimensions(entry: dict[str, Any], weights: dict[str, float]) -> float:
    normalised = normalise_weights(weights)
    return sum(normalised[dimension] * entry["dimensions"][dimension] for dimension in DIMENSIONS)


def p_at_10(
    entries: list[dict[str, Any]],
    *,
    mode: str,
    weights: dict[str, float],
    relevance_weight: float,
    trust_weight: float,
) -> tuple[float, int]:
    if not entries:
        return 0.0, 0
    scored: list[tuple[float, float, int]] = []
    for entry in entries:
        trust = trust_from_dimensions(entry, weights)
        if mode == "relevance":
            primary_score, secondary_score = entry["relevance"], trust
        elif mode == "trust":
            primary_score, secondary_score = trust, entry["relevance"]
        else:
            total = relevance_weight + trust_weight
            final = (
                relevance_weight * entry["relevance"] + trust_weight * trust
            ) / total if total > 0 else trust
            primary_score, secondary_score = final, entry["relevance"]
        scored.append((primary_score, secondary_score, entry["label"]))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    top = scored[:10]
    hits = sum(1 for _, _, label_value in top if label_value >= 1)
    return round(hits / 10.0, 4), len(scored)


def evaluate_queries(
    queries: list[tuple[str, list[dict[str, Any]]]],
    *,
    mode: str,
    weights: dict[str, float],
    relevance_weight: float,
    trust_weight: float,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for query, kind, entries in queries:
        precision, candidate_count = p_at_10(
            entries,
            mode=mode,
            weights=weights,
            relevance_weight=relevance_weight,
            trust_weight=trust_weight,
        )
        rows.append(
            {
                "query": query,
                "kind": kind,
                "precision_at_10": precision,
                "labeled_candidates": candidate_count,
            }
        )
    usable = [row for row in rows if row["labeled_candidates"] >= 5]
    average = round(mean(row["precision_at_10"] for row in usable), 4) if usable else 0.0
    return {"average_p_at_10": average, "queries": rows, "usable_queries": len(usable)}


def render_report(
    *,
    label_path: Path,
    distributions: dict[str, int],
    labelers: list[str],
    baseline: dict[str, Any],
    trust_only: dict[str, Any],
    hybrid: dict[str, Any],
    ablations: dict[str, dict[str, Any]],
    calibration: dict[str, Any] | None,
    config,
    dataset_stats: dict[str, Any],
) -> str:
    silver = any(labeler.startswith("silver") for labeler in labelers)
    try:
        label_display = label_path.resolve().relative_to(PROJECT_DIR).as_posix()
    except ValueError:
        label_display = label_path.as_posix()
    banner = (
        "> **重要说明**：本报告使用的标签来自 `demo_silver_labels.csv`，"
        "由脚本依据公开元数据生成的“银标准”标签，**不是人工标注**。"
        "结果仅用于验证评测流水线可以运行，不能作为人工评测结论或对外宣传数据。"
        if silver
        else "> 本报告使用人工提供的标签文件；仍需保留标注者、标注时间与复核记录。"
    )
    lines = [
        "# 评测与对比实验报告（自动生成）",
        "",
        banner,
        "",
        f"- 标签文件：`{label_display}`",
        f"- 标签分布：优质(2)={distributions['2']}，一般(1)={distributions['1']}，低质(0)={distributions['0']}，空标签={distributions['blank']}",
        f"- 标注者：{', '.join(labelers) if labelers else '未填写'}",
        f"- 当前索引：{dataset_stats['resources']} 条元数据，{dataset_stats['families']} 个版本族",
        f"- 默认可信度权重：{config.weights}",
        f"- 融合权重：相关度 {config.relevance_weight}，可信度 {config.trust_weight}",
        "- 指标：P@10 = 前 10 条中标签为 1 或 2 的比例；仅统计至少有 5 条已标注候选的查询。",
        "",
        "## 1. 对比实验",
        "",
        "| 排序方案 | P@10 | 相对纯相关度变化 | 有效查询数 |",
        "|---|---:|---:|---:|",
    ]
    for name, result in [
        ("基线：纯相关度", baseline),
        ("对照：纯可信度", trust_only),
        ("实验：相关度 + 可信度融合", hybrid),
    ]:
        delta = result["average_p_at_10"] - baseline["average_p_at_10"]
        lines.append(
            f"| {name} | {result['average_p_at_10']:.4f} | {delta:+.4f} | {result['usable_queries']} |"
        )
    lines += [
        "",
        "## 2. 消融实验（默认权重，去掉一个维度后重新归一化）",
        "",
        "| 变体 | P@10 | 相对完整模型变化 |",
        "|---|---:|---:|",
        f"| 完整模型 | {hybrid['average_p_at_10']:.4f} | 0.0000 |",
    ]
    for dimension, result in ablations.items():
        delta = result["average_p_at_10"] - hybrid["average_p_at_10"]
        lines.append(
            f"| 去掉 {dimension} | {result['average_p_at_10']:.4f} | {delta:+.4f} |"
        )
    lines += [
        "",
        "## 3. 分查询结果",
        "",
        "| 查询 | 类别 | 已标注候选数 | 基线 P@10 | 纯可信度 P@10 | 融合 P@10 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    baseline_rows = {
        (row["query"], row["kind"]): row for row in baseline["queries"]
    }
    trust_rows = {(row["query"], row["kind"]): row for row in trust_only["queries"]}
    hybrid_rows = {(row["query"], row["kind"]): row for row in hybrid["queries"]}
    for row in hybrid["queries"]:
        key = (row["query"], row["kind"])
        base_row = baseline_rows.get(key, {})
        trust_row = trust_rows.get(key, {})
        lines.append(
            f"| {row['query']} | {row['kind']} | {row['labeled_candidates']} | "
            f"{base_row.get('precision_at_10', 0):.4f} | "
            f"{trust_row.get('precision_at_10', 0):.4f} | "
            f"{row['precision_at_10']:.4f} |"
        )
    if calibration:
        lines += [
            "",
            "## 4. 权重校准",
            "",
            f"- 搜索网格：`[0.2, 0.25, 0.3, 0.35, 0.4]^4`，仅保留四维和为 1 的组合，共 {calibration['combinations']} 组。",
            f"- 默认权重平均 P@10：{calibration['default_p_at_10']:.4f}",
            f"- 校准后最佳权重：{calibration['best_weights']}",
            f"- 最佳权重平均 P@10：{calibration['best_p_at_10']:.4f}",
            "",
            "> 若使用银标准标签，校准结果与构造标签的规则存在相关性，不能作为人工结论。",
        ]
    lines += [
        "",
        "## 5. 复现方式",
        "",
        "```powershell",
        "cd backend",
        "python -m app.cli seed",
        "python scripts/make_labels.py",
        "python scripts/evaluate.py --labels ../docs/label-set/demo_silver_labels.csv "
        "--report ../docs/reports/evaluation-report.md --calibrate",
        "```",
        "",
        "若已完成人工标注，将 `--labels` 指向人工标注文件，并在报告中填写标注流程与交叉复核记录。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--labels",
        default=str(PROJECT_DIR / "docs" / "label-set" / "demo_silver_labels.csv"),
    )
    parser.add_argument(
        "--report",
        default=str(PROJECT_DIR / "docs" / "reports" / "evaluation-report.md"),
    )
    parser.add_argument(
        "--json-out",
        default=str(PROJECT_DIR / "docs" / "reports" / "evaluation-results.json"),
    )
    parser.add_argument("--calibrate", action="store_true")
    args = parser.parse_args()

    settings = get_settings()
    config = load_scoring_config(settings.scoring_config or None)
    label_path = Path(args.labels).resolve()
    raw_labels, labelers, distributions = load_labels(label_path)
    if not raw_labels:
        print("没有可用的标签行，请先完成标注。")
        return 1

    with SessionLocal() as session:
        labels = label_map_for_primaries(session, raw_labels)
        queries: list[tuple[str, str, list[dict[str, Any]]]] = []
        for query, kind in EVAL_QUERIES:
            entries = collect_candidates(session, settings, query, kind, labels)
            queries.append((query, kind, entries))
        all_resources = session.query(Resource).count()
        families = session.query(Resource.family_id).distinct().count()

    relevance_weight = config.relevance_weight
    trust_weight = config.trust_weight
    weights = config.weights
    baseline = evaluate_queries(
        queries,
        mode="relevance",
        weights=weights,
        relevance_weight=relevance_weight,
        trust_weight=trust_weight,
    )
    trust_only = evaluate_queries(
        queries,
        mode="trust",
        weights=weights,
        relevance_weight=relevance_weight,
        trust_weight=trust_weight,
    )
    hybrid = evaluate_queries(
        queries,
        mode="hybrid",
        weights=weights,
        relevance_weight=relevance_weight,
        trust_weight=trust_weight,
    )
    ablations: dict[str, dict[str, Any]] = {}
    for dimension in DIMENSIONS:
        ablated = dict(weights)
        ablated[dimension] = 0.0
        ablations[dimension] = evaluate_queries(
            queries,
            mode="hybrid",
            weights=ablated,
            relevance_weight=relevance_weight,
            trust_weight=trust_weight,
        )

    calibration = None
    if args.calibrate:
        grid = [0.2, 0.25, 0.3, 0.35, 0.4]
        combinations = [
            combo
            for combo in itertools.product(grid, repeat=4)
            if abs(sum(combo) - 1.0) <= 0.011
        ]
        best_weights = weights
        best_score = -1.0
        default_score = hybrid["average_p_at_10"]
        for combo in combinations:
            candidate_weights = dict(zip(DIMENSIONS, combo))
            result = evaluate_queries(
                queries,
                mode="hybrid",
                weights=candidate_weights,
                relevance_weight=relevance_weight,
                trust_weight=trust_weight,
            )
            if result["average_p_at_10"] > best_score:
                best_score = result["average_p_at_10"]
                best_weights = candidate_weights
        calibration = {
            "combinations": len(combinations),
            "default_p_at_10": default_score,
            "best_weights": best_weights,
            "best_p_at_10": best_score,
        }

    payload = {
        "labels_file": str(label_path),
        "label_distribution": distributions,
        "labelers": labelers,
        "dataset": {"resources": all_resources, "families": families},
        "queries": [{"query": query, "kind": kind, "candidates": len(entries)} for query, kind, entries in queries],
        "baseline_relevance": baseline,
        "trust_only": trust_only,
        "hybrid": hybrid,
        "ablations": ablations,
        "calibration": calibration,
    }
    json_path = Path(args.json_out)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report = render_report(
        label_path=label_path,
        distributions=distributions,
        labelers=labelers,
        baseline=baseline,
        trust_only=trust_only,
        hybrid=hybrid,
        ablations=ablations,
        calibration=calibration,
        config=config,
        dataset_stats={"resources": all_resources, "families": families},
    )
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    print(
        json.dumps(
            {
                "baseline_p_at_10": baseline["average_p_at_10"],
                "trust_only_p_at_10": trust_only["average_p_at_10"],
                "hybrid_p_at_10": hybrid["average_p_at_10"],
                "ablations": {
                    dimension: result["average_p_at_10"] for dimension, result in ablations.items()
                },
                "calibration": calibration,
                "report": str(report_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
