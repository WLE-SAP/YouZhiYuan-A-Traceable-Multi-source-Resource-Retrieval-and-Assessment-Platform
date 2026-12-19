"use client";

import { useEffect, useMemo, useState } from "react";
import {
  BookOpen,
  ChevronDown,
  Database,
  ExternalLink,
  FileText,
  Globe2,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trophy,
} from "lucide-react";

import { getSources } from "@/lib/api";
import { formatDateTime, formatNumber } from "@/lib/format";
import type { SourceInfo } from "@/lib/types";

const GROUPS = [
  { kind: "paper", label: "文献", icon: FileText, note: "公开元数据接口，保留 DOI 与开放获取状态。" },
  { kind: "course", label: "课程", icon: BookOpen, note: "开放课程与学习资源，不抓取课程正文。" },
  { kind: "contest", label: "竞赛", icon: Trophy, note: "赛事公告、黑客松目录与开源备赛项目。" },
] as const;

const DOSSIER_ROWS: { label: string; key: keyof SourceInfo }[] = [
  { label: "授权方式", key: "authorization" },
  { label: "robots 结论", key: "robots" },
  { label: "频率限制", key: "rate_limit" },
  { label: "可获取字段", key: "fields" },
  { label: "失效风险", key: "failure_risk" },
  { label: "失效预案", key: "failure_plan" },
  { label: "许可说明", key: "license_note" },
  { label: "查询提示", key: "query_hint" },
];

export function SourcesView() {
  const [sources, setSources] = useState<SourceInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryTick, setRetryTick] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    getSources()
      .then((data) => {
        if (active) setSources(data);
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "加载失败");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [retryTick]);

  const totalResources = useMemo(
    () => sources.reduce((sum, source) => sum + source.resource_count, 0),
    [sources],
  );

  return (
    <>
      <section className="relative overflow-hidden border-b border-line/70">
        <div className="pointer-events-none absolute -right-24 -top-28 h-96 w-96 rounded-full border border-moss/10 bg-mosslight/40 blur-2xl" />
        <div className="container-page relative pb-10 pt-12 sm:pt-16">
          <p className="eyebrow">Sources & Boundaries</p>
          <h1 className="mt-4 max-w-3xl text-balance font-serif text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
            9 个公开数据源，
            <span className="block text-moss">每一个都写明边界。</span>
          </h1>
          <p className="mt-5 max-w-2xl text-[15px] leading-7 text-ink/65">
            邮知源只通过公开接口或公开检索页获取元数据与摘要，不抓需要登录的内容，
            不采集付费数据库，也不转存全文。每个来源的授权方式、访问频率与失效预案都可以被检查。
          </p>
          <div className="mt-7 flex flex-wrap gap-6">
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold">{sources.length || "—"}</p>
              <p className="mt-1 text-[11px] text-muted">已接入数据源</p>
            </div>
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold">{formatNumber(totalResources)}</p>
              <p className="mt-1 text-[11px] text-muted">当前索引元数据</p>
            </div>
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold">0</p>
              <p className="mt-1 text-[11px] text-muted">需要登录的采集源</p>
            </div>
          </div>
        </div>
      </section>

      <section className="container-page py-10">
        <div className="grid gap-4 md:grid-cols-3">
          {[
            {
              icon: ShieldCheck,
              title: "只取公开信息",
              text: "所有适配器只调用公开接口或公开检索，不登录、不付费、不转存全文，只保存标题、摘要、链接、时间等元数据。",
            },
            {
              icon: Database,
              title: "先合规，再抓取",
              text: "每个源都记录授权方式、robots 结论、访问频率与失效预案；限速、缓存与重试在采集层统一实现，单源失败不影响其它源。",
            },
            {
              icon: Sparkles,
              title: "链接永远可回溯",
              text: "版本族合并只改变展示方式，不覆盖原始来源。每一条结果、每一个来源版本都保留独立链接，随时可以回到原页面核对。",
            },
          ].map((principle) => (
            <div key={principle.title} className="soft-panel rounded-2xl p-5">
              <principle.icon size={19} className="text-moss" />
              <h2 className="mt-3 font-serif text-lg font-semibold">{principle.title}</h2>
              <p className="mt-2 text-xs leading-6 text-ink/65">{principle.text}</p>
            </div>
          ))}
        </div>

        {loading ? (
          <div className="mt-10 grid gap-4 md:grid-cols-2">
            {[0, 1, 2, 3].map((index) => (
              <div key={index} className="paper-panel rounded-2xl p-6">
                <div className="skeleton h-4 w-20 rounded-full" />
                <div className="skeleton mt-3 h-7 w-40 rounded-md" />
                <div className="skeleton mt-4 h-4 w-full rounded-md" />
                <div className="skeleton mt-2 h-4 w-4/5 rounded-md" />
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="paper-panel mt-10 rounded-2xl p-8 text-center">
            <p className="font-serif text-xl font-semibold">数据源档案暂时不可用</p>
            <p className="mt-2 text-sm text-muted">{error}</p>
            <button type="button" className="btn-primary mt-5" onClick={() => setRetryTick((value) => value + 1)}>
              <RefreshCw size={14} /> 重试
            </button>
          </div>
        ) : (
          <div className="mt-10 space-y-12">
            {GROUPS.map((group) => {
              const groupSources = sources
                .filter((source) => source.kind === group.kind)
                .sort((left, right) => right.authority - left.authority);
              if (groupSources.length === 0) return null;
              return (
                <div key={group.kind}>
                  <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line pb-3">
                    <h2 className="flex items-center gap-2 font-serif text-2xl font-semibold">
                      <group.icon size={20} className="text-moss" />
                      {group.label}
                    </h2>
                    <p className="text-xs text-muted">{group.note}</p>
                  </div>
                  <div className="mt-5 grid gap-4 md:grid-cols-2">
                    {groupSources.map((source) => (
                      <article key={source.name} className="paper-panel rounded-2xl p-5 sm:p-6">
                        <div className="flex items-start justify-between gap-4">
                          <div>
                            <p className="eyebrow">
                              {source.category} · {source.official ? "官方来源" : "社区/平台来源"}
                            </p>
                            <h3 className="mt-2 font-serif text-xl font-semibold text-ink">
                              {source.display_name}
                            </h3>
                            <p className="mt-2 text-sm leading-6 text-ink/65">{source.description}</p>
                          </div>
                          <div className="shrink-0 text-right">
                            <p className="font-serif text-3xl font-semibold text-moss">
                              {source.resource_count}
                            </p>
                            <p className="mt-1 text-[10px] text-muted">条元数据</p>
                          </div>
                        </div>

                        <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
                          <span className="chip">权威赋值 {source.authority.toFixed(2)}</span>
                          <span className="chip">版本族 {source.family_count}</span>
                          <span className="chip">
                            {source.last_fetched_at
                              ? `最近抓取 ${formatDateTime(source.last_fetched_at)}`
                              : "尚未抓取"}
                          </span>
                        </div>

                        <p className="mt-4 rounded-xl border border-line/70 bg-paper/55 px-3 py-2 text-[11px] leading-5 text-muted">
                          {source.trust_note}
                        </p>

                        <details className="group mt-4 rounded-xl border border-line/70 bg-paper/35">
                          <summary className="flex cursor-pointer list-none items-center justify-between gap-2 px-3 py-2.5 text-xs font-semibold text-ink/70">
                            查看接入档案
                            <ChevronDown
                              size={14}
                              className="text-muted transition group-open:rotate-180"
                            />
                          </summary>
                          <dl className="space-y-3 border-t border-line/70 px-3 py-3">
                            {DOSSIER_ROWS.map((row) => (
                              <div key={row.key}>
                                <dt className="text-[10px] font-semibold uppercase tracking-[0.16em] text-muted">
                                  {row.label}
                                </dt>
                                <dd className="mt-1 text-xs leading-5 text-ink/70">
                                  {String(source[row.key] ?? "—")}
                                </dd>
                              </div>
                            ))}
                          </dl>
                        </details>

                        <div className="mt-4 flex items-center justify-between gap-2">
                          <a
                            href={source.homepage}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-medium text-moss hover:text-moss-dark"
                          >
                            <Globe2 size={13} /> 访问来源主页
                          </a>
                          <code className="max-w-[55%] truncate rounded bg-paper-deep/50 px-2 py-1 text-[10px] text-muted">
                            {source.api_base}
                          </code>
                        </div>
                      </article>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        <div className="mt-12 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line/70 bg-paper/50 px-5 py-4 text-xs leading-5 text-muted">
          <p>
            每个源的机器可读档案由 <code className="rounded bg-paper-deep/60 px-1">GET /api/sources</code>{" "}
            提供，人工版接入档案位于仓库 docs/sources/。
          </p>
          <a
            href="/docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex shrink-0 items-center gap-1 font-medium text-moss hover:text-moss-dark"
          >
            打开 API 文档 <ExternalLink size={13} />
          </a>
        </div>
      </section>
    </>
  );
}

