# 更新日志

本文件记录面向用户和开发者的可见变化。格式参考 Keep a Changelog，版本号遵循 SemVer。

## [Unreleased]

### 修复

- CI 前端任务改用 Node.js 24，以满足 pnpm 11 对 Node.js 22.13+ 的要求；README 与 `frontend/package.json` 同步标明最低 Node 版本。

## [0.8.0] - 2026-12-19

完整版本说明见 [docs/releases/v0.8.0.md](docs/releases/v0.8.0.md)。

### 新增

- 完成 FastAPI 后端：资源模型、SQLAlchemy/Alembic 迁移、检索、详情、引用、事件埋点、数据源与运行统计接口。
- 接入 9 个公开数据源：OpenAlex、arXiv、Crossref、DOAJ、GitHub、Codeforces、Devpost、MIT OpenCourseWare、Wikiversity。
- 实现采集保护层：每源独立限速、24 小时缓存（Redis 可选、内存回退）、三次指数退避重试、源级失败隔离。
- 实现三层去重与版本族：标题归一化、SimHash、512 维向量、主条目选择和独立来源链接保留。
- 实现四维可信度评分、规则化中文说明、融合排序、场景模板、权重配置、对比/消融/校准脚本。
- 新增 Next.js 前端：检索页、结果卡片、详情页、数据源页、方法与边界页，以及场景模板和筛选器。
- 新增 254 条离线演示快照、200 条标注模板、银标准演示标签和自动评测报告。
- 新增 Dockerfile、Docker Compose、Caddy 生产覆盖文件、GitHub Actions CI、34 项 pytest 测试。
- 新增 9 份数据源接入档案、技术报告、失效演练记录、内测方案、演示视频脚本和验收清单。
- 新增 VS Code 工作区：推荐扩展、解释器、Pytest、ESLint、Tailwind、调试配置、任务和 REST Client 示例。

### 变更

- 根目录 README 更新为当前可运行项目说明；原有的开发计划手册分别归档到 `docs/reference/README.plan.md` 和根目录 `HANDBOOK.md`。
- 新增 `DAILY.md` 开发与测试前后操作手册，并将 DOCKER 自动启动相关约定改为手动启动。
- Compose 项目名固定为 `youzhiyuan`，各服务保留健康检查，但不再配置自动重启策略。
- 版本号从仓库上一版 `0.7` 延续到 `0.8.0`，同步写入 `VERSION`、后端版本常量与前端 `package.json`。
- Python 虚拟环境与前端依赖不提交；仓库提供可复现的 requirements 和 pnpm lockfile。

### 修复

- 修复使用 `token_set_ratio` 导致短标题成为长标题子集时的误合并；改为字符相似度并加入数字冲突、作者对应和摘要门槛约束。
- 修复 OpenAlex/DOAJ 的元数据刷新时间被当作内容更新时间、导致旧资料时效虚高的问题。
- 修复 React 18.3.1 与 Next.js 14 在生产构建错误页预渲染中的 `useContext` 空值问题：固定 React 18.2.0。
- 移除 feedparser 及其需要从源码构建的 `sgmllib3k` 依赖，arXiv Atom 改用标准库解析。
- 修复 `/docs`、`/redoc`、`/openapi.json` 在前端地址下无法直接访问的问题：增加 Next.js rewrite。

### 已知限制

- 大规模正式索引（5 万条）尚未建立；当前演示快照为 254 条元数据、244 个版本族。
- 200 条人工标注、100 份问卷、50 人内测、演示视频尚未完成；自动评测使用银标准标签，不能作为人工结论。
- 默认向量是哈希向量，不是 bge-small-zh；pgvector 尚未接入当前检索路径。
- Docker 容器需要手动启动；Windows 上启用 WSL 2 后需要重启一次电脑。
- 项目尚未指定开源许可证。

## [0.7] - 2026-12-14

- 仓库基线（提交 `a6ccc58`）：项目立项文档、开发手册、基础后端骨架、OpenAlex/arXiv 适配器、Alembic 初始迁移与 PostgreSQL/Redis 的 Compose 配置。

[0.8.0]: https://github.com/WLE-SAP/YouZhiYuan-A-Traceable-Multi-source-Resource-Retrieval-and-Assessment-Platform/releases/tag/v0.8.0
[0.7]: https://github.com/WLE-SAP/YouZhiYuan-A-Traceable-Multi-source-Resource-Retrieval-and-Assessment-Platform/commits/main

