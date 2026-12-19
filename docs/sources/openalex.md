# 源：OpenAlex

- 标识：`openalex`
- 站点：https://openalex.org
- API：https://api.openalex.org/works
- 类别：文献（文献）
- 授权方式：官方开放接口，无需登录；支持 mailto 礼貌池，可选 API key。
- robots 结论：接口型数据源，不解析网页；无需依赖 robots.txt。
- 频率限制：官方建议礼貌使用；本项目默认 1 次/秒。（程序默认最小间隔 1.0 秒）
- 可获取字段：标题、作者、发表日、DOI、来源期刊、开放获取状态、摘要倒排索引、被引次数、主题标签。
- 失效风险：字段结构变化、共享 IP 配额收紧或限流。
- 失效预案：自动重试并记录日志；失败时跳过该源，检索继续使用已有数据；可切换 Crossref 字段映射。
- 权威赋值：0.90（用于来源权威维度）
- 许可说明：元数据以 CC0 为主，具体条款以 OpenAlex 最新说明为准。
- 查询提示：适合英文主题词，如 information retrieval、machine learning。

## 接入说明

开放学术图谱，提供论文、作者、机构与开放获取状态等元数据。

本适配器只调用公开接口、只保存元数据与摘要，不抓取需要登录或付费的内容，不转存全文。
实现文件位于 `backend/app/adapters/openalex.py`，统一继承 `BaseAdapter`。
