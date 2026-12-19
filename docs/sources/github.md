# 源：GitHub

- 标识：`github`
- 站点：https://github.com
- API：https://api.github.com/search/repositories
- 类别：竞赛（竞赛）
- 授权方式：官方 REST API，公开搜索无需登录；可选 GITHUB_TOKEN 提高额度。
- robots 结论：官方 REST API，不抓取仓库网页；不依赖 robots.txt。
- 频率限制：未认证搜索约 10 次/分钟；本项目默认 1 次/秒并支持 token。（程序默认最小间隔 1.0 秒）
- 可获取字段：仓库名、描述、所有者、创建/推送日期、主语言、Star 数、主题标签、许可证、公开链接。
- 失效风险：未认证额度较低；仓库可能改名或删除。
- 失效预案：重试后跳过；保留历史元数据；提示用户以原链接为准。
- 权威赋值：0.70（用于来源权威维度）
- 许可说明：各仓库许可证不同；本项目不复制代码，只索引公开元数据。
- 查询提示：适合英文技术词，如 algorithm contest、python course。

## 接入说明

公开代码仓库检索，可用于查找竞赛题解、算法模板和开源项目。

本适配器只调用公开接口、只保存元数据与摘要，不抓取需要登录或付费的内容，不转存全文。
实现文件位于 `backend/app/adapters/github.py`，统一继承 `BaseAdapter`。
