import os

import httpx

from app.models.resource import ResourceItem, ResourceKind

BASE = "https://api.openalex.org/works"

# 带邮箱可以走"礼貌池"，限流更宽松（不填也能跑，只是更容易被限）
MAILTO = os.getenv("OPENALEX_MAILTO", "")
# 免费申请一个 key 后填进环境变量，可以完全绕开"匿名搜索限流"
# https://openalex.org/rest-api  →  Settings → API key
API_KEY = os.getenv("OPENALEX_API_KEY", "")


def _build_params(query: str, limit: int) -> dict:
    params = {"search": query, "per-page": limit}
    if MAILTO:
        params["mailto"] = MAILTO
    if API_KEY:
        params["api_key"] = API_KEY
    return params


async def fetch(query: str, limit: int = 25) -> list[ResourceItem]:
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(BASE, params=_build_params(query, limit))
        resp.raise_for_status()
        data = resp.json()

    items = []
    for w in data.get("results", []):
        items.append(
            ResourceItem(
                source="openalex",
                source_id=str(w.get("id", "")),
                title=(w.get("title") or "").strip(),
                url=w.get("doi") or w.get("id"),
                kind=ResourceKind.paper,
                published_at=w.get("publication_date"),
                updated_at=None,
                need_login=False,
                has_fulltext=bool(w.get("open_access", {}).get("is_oa")),
                summary="",
                lang=w.get("language"),
            )
        )
    return items
