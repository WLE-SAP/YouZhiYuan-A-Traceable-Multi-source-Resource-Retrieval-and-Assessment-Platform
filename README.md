# 邮知源 · YouZhiYuan

> 一个可溯源的多源资源检索与评估平台
>
> 北京邮电大学 2026 年雏雁计划项目 · 刘佳东、田久康
>
> 当前版本：**v0.8.0**（2026-12-19） · [更新日志](CHANGELOG.md) · [v0.8.0 版本说明](docs/releases/v0.8.0.md)
>
> GitHub：<https://github.com/WLE-SAP/YouZhiYuan-A-Traceable-Multi-source-Resource-Retrieval-and-Assessment-Platform>

邮知源把公开的课程、竞赛与文献资源收进一个检索入口：同一条资料在多个平台出现时合并成一个**版本族**，每条结果按**来源权威、时效、完整度、可得性**四个维度给出可解释的评分与说明，并始终保留回到原文的链接。

系统只索引公开接口与公开页面上的元数据和摘要，不登录、不付费、不转存全文，也不判断内容本身的真伪。

## 当前交付状态

本机项目根目录为 `C:\Users\Administrator\Documents\docs\邮知源`。日常开发、测试、停服务和发布版本的完整步骤见 [DAILY.md](DAILY.md)。

**已经完成并可运行：**

- 9 个公开数据源适配器：OpenAlex、arXiv、Crossref、DOAJ、GitHub、Codeforces、Devpost、MIT OpenCourseWare、Wikiversity
- 统一资源模型、标题归一化、SimHash 指纹、向量相似度与版本族合并
- 四维可信度评分、人话说明、融合排序、场景模板与消融/校准脚本
- FastAPI 检索接口、详情、引用导出、事件埋点、来源档案与管理采集接口
- Next.js 检索页、详情页、数据源页、方法与边界页
- 离线演示快照（254 条公开元数据，合并为 244 个版本族）、一键启动、Docker Compose 配置
- 34 项后端测试，覆盖归一化、去重、评分、引用、缓存、robots、适配器解析、检索与事件接口
- GitHub Actions CI 工作流（后端测试 + 前端类型检查与构建）
- 9 份源接入档案、PDF 项目申请书；开发计划手册见根目录 `HANDBOOK.md`，归档材料见 `docs/reference/`

**尚未替团队完成、需要真实人力的研究任务：**

- 5 万条以上正式索引：需要实际运行采集任务并评估存储/限流；当前仓库提供命令和可扩展适配器
- 200 条**人工**标注与交叉复核：模板已生成在 `docs/label-set/sample-200.csv`
- 100 份问卷与 50 人内测：已提供内测方案与问卷模板，尚未取得真实用户数据
- 3–5 分钟演示视频与最终答辩材料
- 基于人工标签的最终权重校准、对比实验与报告定稿

仓库中的 `demo_silver_labels.csv` 是脚本生成的“银标准”标签，**仅用于验证评测流水线**，不是人工标注，不能作为人工实验结论。详细说明见 [docs/label-set/README.md](docs/label-set/README.md) 与 [docs/reports/evaluation-report.md](docs/reports/evaluation-report.md)。

## 五分钟跑起来（不需要 Docker）

环境要求：Python 3.12、Node.js 22.13+（推荐 24 LTS）、pnpm 11.28.5。默认使用 SQLite，首次启动会自动建表并载入演示快照。

### 1. 启动后端

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

看到 `Uvicorn running on http://127.0.0.1:8000` 即成功。打开：

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

> PowerShell 提示禁止运行脚本时，先执行一次：
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### VS Code 工作区（仓库已配置）

用 VS Code 打开仓库根目录即可。`.vscode/` 已经提供：

- `extensions.json`：推荐安装 Python、Pylance、Ruff、ESLint、Prettier、Tailwind CSS、
  Docker、WSL、Dev Containers、YAML、SQLite Viewer、Even Better TOML、REST Client 等扩展；
- `settings.json`：默认 Python 解释器指向 `backend/.venv`，配置 Pytest 发现路径、ESLint 工作目录、
  Tailwind 语言支持和 Compose 的 YAML 校验；
- `launch.json`：可调试 FastAPI（`uvicorn --reload`）、pytest，以及用 Edge 打开前端；
- `tasks.json`：可运行后端开发/测试/导入快照、前端开发/类型检查/构建，以及 Docker 启停和日志任务。

常用入口：`Ctrl+Shift+P` → **Tasks: Run Task**；`F5` → 选择 **Backend: FastAPI** 或
**Full stack: backend + frontend (Edge)**。首次打开项目时 VS Code 会提示安装推荐扩展。
根目录还提供了 [api-examples.http](api-examples.http)，安装 REST Client 扩展后可直接点击
请求示例，在编辑器中调试检索、详情、引用、事件和管理接口。

### 2. 启动前端

另开一个终端：

```powershell
cd frontend
pnpm install
pnpm dev
```

打开 <http://127.0.0.1:3000>。前端默认把 `/api/*` 代理到 `http://127.0.0.1:8000`（由 `next.config.mjs` 的 rewrite 控制）。

### 3. 验证

```powershell
# 后端（另开终端；无需激活虚拟环境时可使用 .venv\Scripts\python.exe）
cd backend
pytest

# 命令行查看索引概览
python -m app.cli stats

# 未使用 Docker 时，用实时接口采集一个源（会遵守限速与缓存）
python -m app.cli ingest --source openalex --query "information retrieval" --limit 10
```

## 用 Docker Compose 一键启动

```powershell
cd deploy
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
```

- 网页：<http://127.0.0.1:3000>
- 后端：<http://127.0.0.1:8000>
- 后端会自动运行 Alembic 迁移并载入快照；PostgreSQL 与 Redis 由 Compose 提供。
- Compose 为数据库、Redis、后端和前端配置健康检查；不设置自动重启策略，需要时手动启动容器。

生产部署（需要先把 `deploy/Caddyfile` 中的域名改成自己的域名，并把域名解析到服务器）：

```powershell
cd deploy
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Caddy 会自动申请 HTTPS，并把 `/api/*`、`/docs*`、`/openapi.json` 转发到后端，其余请求转发到前端。

> Windows 首次使用 Docker Desktop 需要启用 WSL 2 / 虚拟化功能，通常要重启一次电脑。
> Docker Desktop 不设开机启动，需手动打开；等它显示 **Engine running** 后再执行上面的 Compose 命令。

## 常用命令

在 `backend/` 下执行：

| 命令 | 用途 |
|---|---|
| `python -m app.cli init-db` | 创建数据库表（本地开发可省略，启动时自动建表） |
| `python -m app.cli seed` | 重新导入 `app/data/snapshots/*.json`，幂等 |
| `python -m app.cli stats` | 查看资源、版本族、各源数量 |
| `python -m app.cli ingest --source all --query "machine learning" --limit 20` | 实时采集所有公开源；单源失败不影响其余源 |
| `python -m app.cli ingest --source arxiv --query "..." --limit 20 --no-cache` | 跳过缓存，强制重新采集 |
| `python -m app.cli snapshot --source openalex --query "..." --limit 10` | 单源抓取并保存 JSON 快照 |
| `python scripts/build_snapshots.py` | 按内置查询计划重新构建全部演示快照 |
| `python -m app.cli check-robots --url https://example.com/private` | 检查 URL 是否被 robots.txt 允许 |
| `python scripts/make_labels.py` | 从当前主条目生成 200 条标注模板与银标准演示标签 |
| `python scripts/evaluate.py --labels ../docs/label-set/demo_silver_labels.csv --report ../docs/reports/evaluation-report.md --calibrate` | 生成对比、消融与权重校准报告 |
| `python scripts/render_source_docs.py` | 由唯一元数据源重新生成 `docs/sources/*.md` |

示例：模拟一个源失联（用于阶段 1 的失效演练）：

```powershell
$env:DISABLED_SOURCES="arxiv"
python -m app.cli ingest --source all --query "information retrieval" --limit 1 --no-cache
Remove-Item Env:DISABLED_SOURCES
```

会看到 arXiv 被跳过，其他源照常入库；检索接口继续返回已有结果。演练记录见 [docs/reports/failure-drill.md](docs/reports/failure-drill.md)。

## API 速查

完整交互式文档在 `/docs`。核心接口：

| 方法与路径 | 说明 |
|---|---|
| `GET /api/search`（兼容 `/search`） | 跨源检索；参数：`q`、`kind`、`source`、`need_login`、`has_fulltext`、`since_years`、`sort`、`scene`、`limit`、`offset` |
| `GET /api/items/{id}` | 版本族主条目详情与全部来源链接 |
| `GET /api/items/{id}/citation?style=gbt7714\|bibtex` | 导出引用 |
| `GET /api/sources` | 数据源档案、字段、授权、限制、失效预案与当前数量 |
| `GET /api/config` | 当前权重、阈值与融合参数 |
| `GET /api/stats` | 索引、版本族、事件、平均点击位次等运行统计 |
| `GET /api/scenes` | 三个场景模板 |
| `POST /api/events` | 上报点击事件（查询、结果 ID、位次、停留时长） |
| `GET /api/events/stats` | 点击统计 |
| `POST /api/admin/ingest` | 管理采集，需 `X-Admin-Token`；`source=all` 时逐源隔离 |
| `GET /api/admin/robots?url=...` | 管理检查 robots，需 `X-Admin-Token` |

示例：

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/search?q=信息检索&limit=5"
Invoke-RestMethod "http://127.0.0.1:8000/api/search?scene=course_review&sort=hybrid"
```

管理员接口的默认令牌是 `youzhiyuan-dev`，**部署前必须在 `.env` 中修改**。

## 排序和可信度

默认可信度权重来自初始手册设置，可在 `backend/app/scoring/weights.json` 中调整：

```
trust = 0.35·authority + 0.25·freshness + 0.20·completeness + 0.20·availability
final = 0.55·relevance + 0.45·trust
```

四个维度的含义：

- **来源权威**：来源平台/主体在配置中的公开权威赋值（0–1），不是对单篇内容真伪的判断。
- **时效**：按发布/更新时间分档：180 天内 1.0、365 天内 0.8、730 天内 0.5、1825 天内 0.25、更早 0.1；日期缺失 0.3。
- **完整度**：是否包含摘要、作者、出处、标签等元数据。
- **可得性**：可直接获取全文 1.0，需登录 0.4，其余 0.6。

排序支持 `hybrid`（默认）、`relevance`、`trust`、`newest`；场景模板包括课程复习、竞赛备赛、入门科研。

## 版本族与去重

- 同一类别内才合并；不同类别（课程/竞赛/文献）绝不合并。
- 标题先做全半角、繁简（可选 OpenCC）、噪声后缀等归一化。
- 第一层使用标题字符相似度（默认 ≥95）；标题中的数字必须一致，避免把“Round 1142”与“Round 1143”合并。
- 第二层使用 64 位 SimHash 指纹（汉明距离 ≤3）和语义向量（默认阈值 0.88）；只有在双方都有较长摘要、作者可对应时才启用内容信号，避免模板化摘要造成误合并。
- 作者缺失时会收紧条件；DOI 相同优先合并。
- 每个版本族自动选出“主条目”：官方源优先、有全文优先、无需登录优先、内容较新优先。
- 合并只改变展示，不删除成员；详情页始终列出每个来源的独立链接。

默认向量是确定性的 512 维哈希向量，离线可复现。安装 `sentence-transformers` 并配置 `EMBEDDING_BACKEND=sentence-transformers` 后可切换 `BAAI/bge-small-zh-v1.5`；模型不可用时自动回退到哈希向量。

## 数据源

| 类别 | 数据源 | 接入方式 |
|---|---|---|
| 文献 | OpenAlex | 官方 JSON API |
| 文献 | arXiv | 官方 Atom API |
| 文献 | Crossref | 官方 REST API |
| 文献 | DOAJ | 官方开放获取 API |
| 竞赛 | GitHub | 官方搜索 REST API |
| 竞赛 | Codeforces | 官方 API |
| 竞赛 | Devpost | 公开赛事 JSON 接口 |
| 课程 | MIT OpenCourseWare | MIT 公开课程搜索接口 |
| 课程 | Wikiversity | MediaWiki 公开 API |

没有采用 Semantic Scholar 作为演示源：无 API key 时持续返回 429，不利于离线演示；可在后续以可选适配器补充。每个源的授权、robots 结论、频率限制、字段与失效预案见 [docs/sources/](docs/sources/) 与 `GET /api/sources`。部分源有官方/社区 API key 配置项，见 `backend/.env.example`。

## 项目结构

```
邮知源/
├── backend/
│   ├── app/
│   │   ├── adapters/        9 个数据源适配器 + 统一基类
│   │   ├── api/             FastAPI 路由与响应模型
│   │   ├── jobs/            APScheduler 定时采集
│   │   ├── models/          Pydantic 资源条目 + SQLAlchemy 表
│   │   ├── processing/      归一化、指纹、向量、去重证据
│   │   ├── scoring/         四维评分、说明、权重配置
│   │   ├── services/        采集入库、缓存、检索、版本族
│   │   ├── data/snapshots/  离线演示快照（9 个 JSON）
│   │   └── main.py          FastAPI 应用入口
│   ├── migrations/          Alembic 迁移
│   ├── scripts/             快照、标签、评测、源文档生成
│   └── tests/               34 项 pytest
├── frontend/                Next.js App Router + TypeScript + Tailwind + Recharts
├── deploy/                  Docker Compose、Caddy 配置
├── .vscode/                 VS Code 推荐扩展、设置、调试与任务
├── DAILY.md                 开发与测试前后操作手册
├── VERSION / CHANGELOG.md   版本号与更新日志
├── docs/
│   ├── sources/             9 份源接入档案
│   ├── label-set/           200 条标注模板与银标准演示标签
│   ├── reports/             技术报告、评测报告、失效演练、内测方案
│   ├── releases/            每个版本的发布说明
│   └── reference/           原项目计划说明、Linux DAILY 与立项申请书
└── README.md
```

## 工程实现说明

- **本地默认 SQLite**：零配置即可运行；生产用 PostgreSQL（`DATABASE_URL=postgresql+psycopg://...`）。表结构由 Alembic 管理，应用启动时可选自动建表。
- **Redis 可选**：`REDIS_URL` 未配置或不可达时自动回退进程内 TTL 缓存；缓存键形如 `fetch:v1:{source}:{query}:{limit}`，默认 24 小时。
- **限速、缓存、重试**：每个适配器继承 `BaseAdapter`，统一实现最小请求间隔、三次指数退避重试、噪声日志；采集失败的源被隔离，不影响其他源。
- **合规**：只使用公开接口/公开检索，不登录、不抓取付费数据库、不转存全文；适配器只取元数据与摘要。`RobotsChecker` 提供给将来任何 HTML 列表页或管理检查使用。
- **事件埋点**：前端点击“回到原文”时写入 `events` 表；记录查询、结果 ID、位次、停留时长和匿名会话标识。未接入第三方统计。
- **引用**：支持 GB/T 7714-2015 在线引用与 BibTeX；引用前请人工核对作者、题名、年份和链接。
- **管理接口安全**：默认开发令牌仅供本地演示；生产环境必须设置长随机 `ADMIN_TOKEN`。
- **前端性能**：首屏与查询结果按需请求；Recharts 仅用于详情页图表；可访问性包含语义标签、进度条 ARIA 与键盘可用控件。

## 文档索引

- [技术报告](docs/reports/technical-report.md)
- [开发与测试前后操作手册](DAILY.md)
- [更新日志](CHANGELOG.md) / [v0.8.0 版本说明](docs/releases/v0.8.0.md)
- [评测与对比实验报告](docs/reports/evaluation-report.md)
- [失效演练记录](docs/reports/failure-drill.md)
- [内测方案与问卷模板](docs/reports/internal-test-plan.md)
- [演示视频脚本](docs/reports/demo-video-script.md)
- [VS Code 与 Docker 环境记录](docs/reports/development-environment.md)
- [验收清单](docs/reports/acceptance-checklist.md)
- [标注集说明](docs/label-set/README.md)
- [开发计划手册（历史规划）](HANDBOOK.md) / [原开发计划说明](docs/reference/README.plan.md)

## 说明与限制

- 系统**不判断内容真伪**，只评估来源与内容形态；评分不能替代教师、导师或审稿人的专业判断。
- 评分权重与去重阈值是工程参数，不是自然定律。当前权重来自手册初始值；已提供校准脚本，但尚未用人工样本完成最终校准。
- 中英文查询扩展是显式短语映射表，不是大模型翻译；它只提高召回率，不代表语义理解。
- 目前演示快照只覆盖有限查询主题；更多查询可通过实时采集或扩充快照计划获得。
- 自动化评测报告使用了银标准标签，存在构标规则与评分维度的相关性，不能替代人工评测。
- 前端构建与后端测试已在本地验证；Docker Desktop 已安装，容器配置已通过静态校验，但需重启 Windows 后才能启动引擎并做容器实机验证。

## 许可

本项目为课程/科研原型，尚未指定开源许可证。若需公开发布，请由项目组补充 `LICENSE` 文件，并遵守各数据源的许可与使用条款。数据源元数据与摘要的版权归原平台/作者所有。
