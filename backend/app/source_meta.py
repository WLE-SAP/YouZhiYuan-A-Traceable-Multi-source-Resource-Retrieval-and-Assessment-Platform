"""Static, auditable metadata for every integrated data source.

The same metadata is exposed by ``GET /api/sources`` and should stay in sync
with ``docs/sources/*.md``.  Nothing here grants data access by itself; each
adapter still uses only public endpoints and metadata fields.
"""

from dataclasses import asdict, dataclass


KIND_LABELS = {"course": "课程", "contest": "竞赛", "paper": "文献"}


@dataclass(frozen=True)
class SourceMeta:
    name: str
    display_name: str
    kind: str
    category: str
    homepage: str
    api_base: str
    description: str
    authorization: str
    robots: str
    rate_limit: str
    interval_seconds: float
    fields: str
    failure_risk: str
    failure_plan: str
    authority: float
    official: bool
    source_priority: int
    trust_note: str
    license_note: str
    query_hint: str

    def as_dict(self) -> dict:
        return asdict(self)


SOURCE_CATALOG: dict[str, SourceMeta] = {
    "openalex": SourceMeta(
        name="openalex",
        display_name="OpenAlex",
        kind="paper",
        category="文献",
        homepage="https://openalex.org",
        api_base="https://api.openalex.org/works",
        description="开放学术图谱，提供论文、作者、机构与开放获取状态等元数据。",
        authorization="官方开放接口，无需登录；支持 mailto 礼貌池，可选 API key。",
        robots="接口型数据源，不解析网页；无需依赖 robots.txt。",
        rate_limit="官方建议礼貌使用；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="标题、作者、发表日、DOI、来源期刊、开放获取状态、摘要倒排索引、被引次数、主题标签。",
        failure_risk="字段结构变化、共享 IP 配额收紧或限流。",
        failure_plan="自动重试并记录日志；失败时跳过该源，检索继续使用已有数据；可切换 Crossref 字段映射。",
        authority=0.90,
        official=True,
        source_priority=9,
        trust_note="来源为开放学术数据库，元数据经过结构化整理",
        license_note="元数据以 CC0 为主，具体条款以 OpenAlex 最新说明为准。",
        query_hint="适合英文主题词，如 information retrieval、machine learning。",
    ),
    "arxiv": SourceMeta(
        name="arxiv",
        display_name="arXiv",
        kind="paper",
        category="文献",
        homepage="https://arxiv.org",
        api_base="https://export.arxiv.org/api/query",
        description="预印本论文库，提供 Atom/XML 格式的检索结果与摘要。",
        authorization="官方公开 API，无需登录；按官方使用说明控制请求频率。",
        robots="官方 Atom 接口，不抓取网页；不依赖 robots.txt。",
        rate_limit="官方要求请求间隔至少 3 秒；本项目默认 3.2 秒/次。",
        interval_seconds=3.2,
        fields="标题、作者、摘要、提交/更新日期、arXiv ID、DOI、分类标签、PDF 链接。",
        failure_risk="查询语法错误、临限流或 XML 结构变化。",
        failure_plan="重试三次后跳过；保留已入库元数据；以 OpenAlex/Crossref 作为同主题补充。",
        authority=0.85,
        official=True,
        source_priority=9,
        trust_note="来源为学术预印本平台，可追溯到作者提交的原始版本",
        license_note="论文版权归作者，具体许可见 arXiv 页面；本项目只索引元数据与摘要。",
        query_hint="适合英文主题词；多词查询会用引号保持短语。",
    ),
    "crossref": SourceMeta(
        name="crossref",
        display_name="Crossref",
        kind="paper",
        category="文献",
        homepage="https://www.crossref.org",
        api_base="https://api.crossref.org/works",
        description="出版机构 DOI 注册元数据接口，覆盖期刊、会议与书籍章节。",
        authorization="官方公开 REST API，无需登录；建议在请求中带 mailto。",
        robots="官方 REST API，不抓取网页；不依赖 robots.txt。",
        rate_limit="礼貌池建议；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="标题、作者、期刊/会议、发表日期、DOI、出版方、摘要、主题标签、许可证信息。",
        failure_risk="部分条目没有摘要或日期；出版方元数据质量不一。",
        failure_plan="缺失字段保持为空并降低完整度评分；重试失败时跳过该源；本地快照兜底。",
        authority=0.85,
        official=True,
        source_priority=8,
        trust_note="来源为出版机构登记的 DOI 元数据",
        license_note="不同出版方许可证不同；本项目仅保存公开元数据并跳转原文。",
        query_hint="适合英文主题词、DOI、论文标题。",
    ),
    "doaj": SourceMeta(
        name="doaj",
        display_name="DOAJ",
        kind="paper",
        category="文献",
        homepage="https://doaj.org",
        api_base="https://doaj.org/api/search/articles",
        description="开放获取期刊目录，返回开放获取论文的题录、摘要与全文链接。",
        authorization="官方公开 API，无需登录。",
        robots="官方 API，不抓取网页；不依赖 robots.txt。",
        rate_limit="官方未要求密钥；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="标题、作者、期刊、年份/月份、摘要、DOI、开放获取全文链接、主题词。",
        failure_risk="开放获取论文覆盖范围有限，部分条目字段稀疏。",
        failure_plan="与 OpenAlex/Crossref 交叉补充；失败时跳过该源；本地快照兜底。",
        authority=0.85,
        official=True,
        source_priority=8,
        trust_note="来源为开放获取期刊目录收录的论文元数据",
        license_note="DOAJ 本身与收录期刊许可证分别适用；仅索引元数据与摘要。",
        query_hint="适合开放获取论文主题词。",
    ),
    "github": SourceMeta(
        name="github",
        display_name="GitHub",
        kind="contest",
        category="竞赛",
        homepage="https://github.com",
        api_base="https://api.github.com/search/repositories",
        description="公开代码仓库检索，可用于查找竞赛题解、算法模板和开源项目。",
        authorization="官方 REST API，公开搜索无需登录；可选 GITHUB_TOKEN 提高额度。",
        robots="官方 REST API，不抓取仓库网页；不依赖 robots.txt。",
        rate_limit="未认证搜索约 10 次/分钟；本项目默认 1 次/秒并支持 token。",
        interval_seconds=1.0,
        fields="仓库名、描述、所有者、创建/推送日期、主语言、Star 数、主题标签、许可证、公开链接。",
        failure_risk="未认证额度较低；仓库可能改名或删除。",
        failure_plan="重试后跳过；保留历史元数据；提示用户以原链接为准。",
        authority=0.70,
        official=False,
        source_priority=4,
        trust_note="来源为开源社区仓库，质量取决于维护者与社区",
        license_note="各仓库许可证不同；本项目不复制代码，只索引公开元数据。",
        query_hint="适合英文技术词，如 algorithm contest、python course。",
    ),
    "codeforces": SourceMeta(
        name="codeforces",
        display_name="Codeforces",
        kind="contest",
        category="竞赛",
        homepage="https://codeforces.com",
        api_base="https://codeforces.com/api",
        description="算法竞赛平台公开 API，提供赛事列表、时间与公开入口。",
        authorization="官方公开 API，无需登录。",
        robots="官方 API，不抓取比赛页面；不依赖 robots.txt。",
        rate_limit="按官方 API 使用习惯保守限制；本项目默认 2 次/秒。",
        interval_seconds=2.0,
        fields="比赛 ID、名称、赛制、开始时间、时长、阶段、公开比赛链接。",
        failure_risk="接口偶尔不可用；部分字段变动；只覆盖该平台赛事。",
        failure_plan="重试后跳过；使用本地快照；赛事资源以原站最新公告为准。",
        authority=0.80,
        official=True,
        source_priority=7,
        trust_note="来源为竞赛平台官方公开的赛事信息",
        license_note="平台内容版权归 Codeforces 与题目作者；仅索引公开赛事元数据。",
        query_hint="适合算法竞赛、编程竞赛类查询。",
    ),
    "devpost": SourceMeta(
        name="devpost",
        display_name="Devpost",
        kind="contest",
        category="竞赛",
        homepage="https://devpost.com",
        api_base="https://devpost.com/api/hackathons",
        description="黑客松与创新竞赛目录公开接口，提供赛事主题、时间与报名入口。",
        authorization="公开赛事目录接口，无需登录。",
        robots="官方公开 JSON 接口，不抓取网页；不依赖 robots.txt。",
        rate_limit="保守限制；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="赛事 ID、名称、简介、主办方、主题、提交时间、地点、公开链接、报名状态。",
        failure_risk="接口分页或字段变化；主要覆盖 Devpost 平台赛事。",
        failure_plan="重试后跳过；使用本地快照；链接始终回到赛事原始页面。",
        authority=0.75,
        official=True,
        source_priority=6,
        trust_note="来源为竞赛平台官方赛事目录",
        license_note="赛事信息版权归主办方与平台；仅索引公开元数据。",
        query_hint="适合黑客松、创新竞赛、编程竞赛类查询。",
    ),
    "mit_ocw": SourceMeta(
        name="mit_ocw",
        display_name="MIT OpenCourseWare",
        kind="course",
        category="课程",
        homepage="https://ocw.mit.edu",
        api_base="https://open.mit.edu/api/v0/search/",
        description="MIT 开放课程搜索接口，提供课程名称、简介、院系、难度与开放资料标签。",
        authorization="MIT 开放课程公开检索接口，无需登录；仅使用课程元数据。",
        robots="MIT OCW 的 robots.txt 允许访问；本项目调用官方公开搜索接口，不抓取课程正文。",
        rate_limit="保守限制；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="课程标题、编号、简介、院系、主题、学期/年份、授课教师、课程资料标签、公开链接。",
        failure_risk="检索接口参数或返回结构变化；只覆盖 MIT 课程。",
        failure_plan="重试后跳过；本地快照兜底；共享通用课程字段映射到其他课程源。",
        authority=0.90,
        official=True,
        source_priority=9,
        trust_note="来源为 MIT OpenCourseWare 官方开放课程",
        license_note="MIT OCW 内容多为 CC BY-NC-SA 4.0；本项目仅索引元数据并跳转原课程。",
        query_hint="适合英文课程主题，如 computer science、data structures。",
    ),
    "wikiversity": SourceMeta(
        name="wikiversity",
        display_name="Wikiversity",
        kind="course",
        category="课程",
        homepage="https://en.wikiversity.org",
        api_base="https://en.wikiversity.org/w/api.php",
        description="维基大学公开学习资源接口，提供课程/学习项目页面与摘要。",
        authorization="MediaWiki 公开 API，无需登录；可注册应用 User-Agent。",
        robots="MediaWiki API 为官方接口；不抓取网页正文；站点 robots 以 Wikimedia 政策为准。",
        rate_limit="Wikimedia 要求合理客户端标识与请求频率；本项目默认 1 次/秒。",
        interval_seconds=1.0,
        fields="页面 ID、标题、摘要、修订日期、页面链接、语言。",
        failure_risk="页面质量由社区维护；接口与字段可能变化。",
        failure_plan="重试后跳过；本地快照兜底；以 MIT OCW 作为权威课程来源互补。",
        authority=0.65,
        official=False,
        source_priority=3,
        trust_note="来源为维基大学社区维护的学习资源，需结合原文判断",
        license_note="内容通常为 CC BY-SA；本项目只保存摘要与页面链接。",
        query_hint="适合英文课程主题。",
    ),
}


def get_source_meta(name: str) -> SourceMeta:
    if name not in SOURCE_CATALOG:
        raise KeyError(f"未知数据源: {name}")
    return SOURCE_CATALOG[name]


def source_authority(name: str) -> float:
    meta = SOURCE_CATALOG.get(name)
    return meta.authority if meta else 0.40


def source_display_name(name: str) -> str:
    meta = SOURCE_CATALOG.get(name)
    return meta.display_name if meta else name

