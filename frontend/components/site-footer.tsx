import Link from "next/link";
import { ShieldCheck } from "lucide-react";

export function SiteFooter() {
  return (
    <footer className="mt-20 border-t border-line/80 bg-paper-deep/35">
      <div className="container-page grid gap-10 py-12 md:grid-cols-[1.2fr_1fr_1fr]">
        <div>
          <div className="flex items-center gap-3">
            <span className="brand-seal h-8 w-8 rounded-lg text-lg">邮</span>
            <span className="font-serif text-lg font-semibold">邮知源</span>
          </div>
          <p className="mt-4 max-w-sm text-sm leading-6 text-ink/60">
            面向学习与科研的可溯源多源资源检索与评估平台。把散落在各平台的公开资料收进一个入口，并保留每一次回到原文的机会。
          </p>
        </div>
        <div>
          <p className="eyebrow">边界</p>
          <ul className="mt-4 space-y-2 text-sm leading-6 text-ink/60">
            <li>只索引公开元数据与摘要，不转存全文</li>
            <li>不抓取需要登录或付费的内容</li>
            <li>不判断内容真伪，只说明来源与形态</li>
          </ul>
        </div>
        <div>
          <p className="eyebrow">项目</p>
          <div className="mt-4 space-y-2 text-sm text-ink/60">
            <p>北京邮电大学 · 2026 雏雁计划</p>
            <p>刘佳东 · 田久康</p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/about" className="link-quiet">
                方法与边界
              </Link>
              <Link href="/sources" className="link-quiet">
                数据源
              </Link>
              <a href="/docs" className="link-quiet" target="_blank" rel="noreferrer">
                API 文档
              </a>
            </div>
          </div>
        </div>
      </div>
      <div className="border-t border-line/60">
        <div className="container-page flex flex-col gap-2 py-5 text-[11px] leading-5 text-muted sm:flex-row sm:items-center sm:justify-between">
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck size={13} /> 评分只反映来源与内容形态，不判定内容本身的真伪。
          </span>
          <span>© 2026 邮知源 · 原型演示</span>
        </div>
      </div>
    </footer>
  );
}

