# 源：Wikiversity

- 标识：`wikiversity`
- 站点：https://en.wikiversity.org
- API：https://en.wikiversity.org/w/api.php
- 类别：课程（课程）
- 授权方式：MediaWiki 公开 API，无需登录；可注册应用 User-Agent。
- robots 结论：MediaWiki API 为官方接口；不抓取网页正文；站点 robots 以 Wikimedia 政策为准。
- 频率限制：Wikimedia 要求合理客户端标识与请求频率；本项目默认 1 次/秒。（程序默认最小间隔 1.0 秒）
- 可获取字段：页面 ID、标题、摘要、修订日期、页面链接、语言。
- 失效风险：页面质量由社区维护；接口与字段可能变化。
- 失效预案：重试后跳过；本地快照兜底；以 MIT OCW 作为权威课程来源互补。
- 权威赋值：0.65（用于来源权威维度）
- 许可说明：内容通常为 CC BY-SA；本项目只保存摘要与页面链接。
- 查询提示：适合英文课程主题。

## 接入说明

维基大学公开学习资源接口，提供课程/学习项目页面与摘要。

本适配器只调用公开接口、只保存元数据与摘要，不抓取需要登录或付费的内容，不转存全文。
实现文件位于 `backend/app/adapters/wikiversity.py`，统一继承 `BaseAdapter`。
