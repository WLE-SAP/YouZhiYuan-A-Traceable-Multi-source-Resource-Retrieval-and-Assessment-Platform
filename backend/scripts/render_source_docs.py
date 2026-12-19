"""Generate docs/sources/*.md from the single source of truth in app/source_meta.py."""

from __future__ import annotations

import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.source_meta import SOURCE_CATALOG, KIND_LABELS  # noqa: E402


TEMPLATE = """# 源：{display_name}

- 标识：`{name}`
- 站点：{homepage}
- API：{api_base}
- 类别：{category}（{kind_label}）
- 授权方式：{authorization}
- robots 结论：{robots}
- 频率限制：{rate_limit}（程序默认最小间隔 {interval_seconds} 秒）
- 可获取字段：{fields}
- 失效风险：{failure_risk}
- 失效预案：{failure_plan}
- 权威赋值：{authority:.2f}（用于来源权威维度）
- 许可说明：{license_note}
- 查询提示：{query_hint}

## 接入说明

{description}

本适配器只调用公开接口、只保存元数据与摘要，不抓取需要登录或付费的内容，不转存全文。
实现文件位于 `backend/app/adapters/{name}.py`，统一继承 `BaseAdapter`。
"""


def main() -> int:
    out_dir = PROJECT_DIR / "docs" / "sources"
    out_dir.mkdir(parents=True, exist_ok=True)
    index_lines = [
        "# 数据源接入档案",
        "",
        "本目录共 {count} 份接入档案，与 `GET /api/sources` 及 "
        "`backend/app/source_meta.py` 保持一致。核查日期：2026-12-19。",
        "",
        "| 源 | 类别 | 授权 | 频率 | 字段 | 失效预案 |",
        "|---|---|---|---|---|---|",
    ]
    for name, meta in SOURCE_CATALOG.items():
        text = TEMPLATE.format(
            **meta.as_dict(),
            kind_label=KIND_LABELS.get(meta.kind, meta.kind),
        )
        (out_dir / f"{name}.md").write_text(text, encoding="utf-8")
        index_lines.append(
            f"| [{meta.display_name}](./{name}.md) | {meta.category} | "
            f"{meta.authorization} | {meta.rate_limit} | {meta.fields} | {meta.failure_plan} |"
        )
    (out_dir / "README.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print(f"生成 {len(SOURCE_CATALOG)} 份源接入档案 -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

