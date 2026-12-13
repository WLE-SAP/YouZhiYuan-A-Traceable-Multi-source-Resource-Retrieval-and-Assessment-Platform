from datetime import date
from enum import Enum
from pydantic import BaseModel, HttpUrl


class ResourceKind(str, Enum):
    course = "course"  # 课程学习资料
    contest = "contest"  # 竞赛备赛资料
    paper = "paper"  # 文献


class ResourceItem(BaseModel):
    source: str  # 数据源标识，如 openalex
    source_id: str  # 该源内的唯一 id
    title: str
    url: HttpUrl
    kind: ResourceKind
    published_at: date | None = None
    updated_at: date | None = None
    need_login: bool = False  # 要不要登录才能看
    has_fulltext: bool = False  # 能不能直接拿到全文
    summary: str = ""
    lang: str | None = None
