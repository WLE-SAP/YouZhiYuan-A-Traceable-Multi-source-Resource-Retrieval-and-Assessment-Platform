import feedparser
import httpx
from app.models.resource import ResourceItem, ResourceKind

BASE = "http://export.arxiv.org/api/query"


async def fetch(query: str, limit: int = 25) -> list[ResourceItem]:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            BASE, params={"search_query": f"all:{query}", "max_results": limit}
        )
        resp.raise_for_status()
    feed = feedparser.parse(resp.text)  # 注意：arXiv 返回的是 XML，不是 JSON

    items = []
    for e in feed.entries:
        items.append(
            ResourceItem(
                source="arxiv",
                source_id=e.id.rsplit("/", 1)[-1],
                title=e.title.replace("\n", " ").strip(),
                url=e.link,
                kind=ResourceKind.paper,
                published_at=e.published[:10],
                updated_at=e.updated[:10],
                need_login=False,
                has_fulltext=True,
                summary=e.summary.replace("\n", " ").strip()[:500],
                lang="en",
            )
        )
    return items
