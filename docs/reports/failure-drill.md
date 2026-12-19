# 阶段 1 失效演练记录

- 演练日期：2026-12-19
- 环境：本地 SQLite 演示库，9 个适配器，`DISABLED_SOURCES=arxiv`
- 目的：验证单个数据源不可用时，采集任务和检索服务仍可用

## 演练步骤

```powershell
cd backend
$env:DISABLED_SOURCES = "arxiv"
python -m app.cli ingest --source all --query "information retrieval" --limit 1 --no-cache
Remove-Item Env:DISABLED_SOURCES
```

## 实测结果

- `arxiv` 在采集前被配置禁用，适配器未被调用；CLI 打印失败原因后继续执行。
- 其余 8 个源均被调用并向数据库写入/更新 1 条：
  - OpenAlex、Crossref、DOAJ、Codeforces、Devpost 命中已有记录并更新 5 条；
  - GitHub、MIT OpenCourseWare、Wikiversity 新增 3 条。
- 本轮聚合统计：`fetched=8`、`created=3`、`updated=5`、`failed_sources=["arxiv"]`；CLI 以非零退出码结束（用于提醒定时任务有源失败），但未中断其他源。
- 演练后立即请求 `GET /api/search?q=information%20retrieval&limit=1`，返回 `total=51`，检索正常，没有抛出 5xx。
- 已有 arXiv 数据没有被删除，仍可被检索；这符合“保留上次成功索引、标注抓取时间”的可用性策略。

## 结论与后续

1. 单源失败被隔离在适配器执行阶段；数据库事务在单个条目入库时提交，其他源不受影响。
2. 后续应在界面中把“本次采集失败”的来源显式标成“最近抓取失败”，避免用户误以为该源仍是最新。
3. 定时任务应把 `failed_sources` 写入监控日志；连续失败达到阈值时告警。
4. 当前代码提供 `DISABLED_SOURCES` 作为可重复演练开关；该开关只影响采集，不影响已有索引展示。

