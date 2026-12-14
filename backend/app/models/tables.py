"""数据库表定义（SQLAlchemy 2.0 风格）。

跟 models/resource.py 的关系：
- resource.py 里是 Pydantic 模型，负责“接口进出的数据长什么样、合不合规”
- 这里是对应的数据库表，负责“数据怎么落到 PostgreSQL”
两边字段保持一一对应，改一边记得改另一边。
"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    MetaData,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 统一约束命名，后面加索引/外键时名字可预期，也方便回滚
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Resource(Base):
    """一条资源。字段与 Pydantic 的 ResourceItem 对应。"""

    __tablename__ = "resources"
    __table_args__ = (
        # 同一个源里 source_id 唯一，入库时据此做 on conflict do nothing
        UniqueConstraint("source", "source_id", name="uq_resources_source_source_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(64), index=True)          # openalex / arxiv
    source_id: Mapped[str] = mapped_column(String(256))
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(16), index=True)            # course / contest / paper
    published_at: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    updated_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    need_login: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    has_fulltext: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    summary: Mapped[str] = mapped_column(Text, default="", server_default="")
    lang: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:  # 调试时打印好看点
        return f"<Resource {self.source}:{self.source_id} {self.title[:30]!r}>"
