"""连通性自检：确认 OpenAlex 适配器能正常拿到数据。

用法（**必须在 backend/ 目录下运行**，因为 `app` 包在 backend/ 里）：

    cd ~/文档/docs/邮知源/backend
    source .venv/bin/activate
    python scripts/check_openalex.py                 # 默认查 information retrieval
    python scripts/check_openalex.py "large language model"

退出码：
    0 = 拿到数据
    2 = 网络通了，但 OpenAlex 在限流（等一会儿或配 API key 再来）
    1 = 其他失败（网络不通 / 代码报错）
"""

import asyncio
import sys
import time
from pathlib import Path

import httpx

# 把 backend/ 加进 sys.path，这样不论从哪个目录运行都能 import app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.adapters.openalex import fetch  # noqa: E402

QUERY = sys.argv[1] if len(sys.argv) > 1 else "information retrieval"
MAX_ATTEMPTS = 3


def _explain_429(resp: httpx.Response) -> str:
    """OpenAlex 的 429 响应体里自带原因，直接透出来。"""
    try:
        body = resp.json()
    except Exception:
        return resp.text[:200]
    return body.get("message") or body.get("error") or str(body)


async def main() -> int:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        started = time.monotonic()
        try:
            items = await fetch(QUERY)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status != 429:
                print(f"[失败] HTTP {status}：{exc.request.url}")
                return 1

            # 429 说明服务器是通的，只是拒绝服务——不是你的网络问题
            wait = int(exc.response.headers.get("retry-after", "40")) + 1
            print(f"[第 {attempt}/{MAX_ATTEMPTS} 次] 429：{_explain_429(exc.response)}")
            if attempt == MAX_ATTEMPTS:
                print(
                    "[被限流] 网络本身是通的（服务器有回应），只是 OpenAlex 对匿名搜索临时限流。\n"
                    "  三个办法：① 过几分钟再跑一次；② 申请免费 API key 后 export OPENALEX_API_KEY=xxx；\n"
                    "  ③ 用 filter 查询（不碰搜索集群）临时验证连通性。"
                )
                return 2
            print(f"  等 {wait}s 再试…")
            await asyncio.sleep(wait)
            continue
        except httpx.HTTPError as exc:
            print(f"[失败] 网络错误：{type(exc).__name__}: {exc}")
            return 1

        cost = time.monotonic() - started
        print(f"[成功] 查询 {QUERY!r} 拿到 {len(items)} 条，用时 {cost:.1f}s")
        for item in items[:3]:
            print(f"  - {item.title[:60]}")
            print(f"    {item.url}  ({item.published_at})")
        if items:
            print(f"  字段抽查：source={items[0].source} kind={items[0].kind} "
                  f"fulltext={items[0].has_fulltext}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
