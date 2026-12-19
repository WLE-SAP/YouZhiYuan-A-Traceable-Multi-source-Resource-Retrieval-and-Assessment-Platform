"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  Check,
  Clock3,
  Copy,
  ExternalLink,
  FileText,
  Info,
  Layers3,
  LockKeyhole,
  RefreshCw,
  Users,
} from "lucide-react";

import { ScoreBars } from "@/components/score-bars";
import { ScoreRadar } from "@/components/score-radar";
import { TrustBadge } from "@/components/trust-badge";
import { getConfig, getItem, trackClick } from "@/lib/api";
import { formatDate, formatDateTime, scoreToPercent } from "@/lib/format";
import type { ConfigInfo, SearchItem } from "@/lib/types";

function getSessionId(): string | undefined {
  if (typeof window === "undefined") return undefined;
  try {
    const key = "youzhiyuan_event_session";
    let value = window.localStorage.getItem(key);
    if (!value) {
      value =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID()
          : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
      window.localStorage.setItem(key, value);
    }
    return value;
  } catch {
    return undefined;
  }
}

function DetailSkeleton() {
  return (
    <div className="container-page py-12">
      <div className="skeleton h-4 w-36 rounded-full" />
      <div className="skeleton mt-8 h-8 w-28 rounded-full" />
      <div className="skeleton mt-4 h-12 w-4/5 rounded-lg" />
      <div className="skeleton mt-3 h-5 w-1/2 rounded-md" />
      <div className="mt-10 grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="paper-panel rounded-2xl p-6">
          <div className="skeleton h-5 w-32 rounded-full" />
          <div className="skeleton mt-5 h-4 w-full rounded-md" />
          <div className="skeleton mt-2 h-4 w-11/12 rounded-md" />
          <div className="skeleton mt-2 h-4 w-4/5 rounded-md" />
        </div>
        <div className="paper-panel rounded-2xl p-6">
          <div className="skeleton h-8 w-28 rounded-full" />
          <div className="skeleton mt-5 h-40 w-full rounded-xl" />
        </div>
      </div>
    </div>
  );
}

export function ItemDetail({ id }: { id: string }) {
  const [item, setItem] = useState<SearchItem | null>(null);
  const [config, setConfig] = useState<ConfigInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [retryTick, setRetryTick] = useState(0);
  const [copied, setCopied] = useState(false);
  const mountedAt = useRef(Date.now());

  useEffect(() => {
    mountedAt.current = Date.now();
    let active = true;
    setLoading(true);
    setError(null);
    getItem(id)
      .then((data) => {
        if (active) setItem(data);
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : "加载失败");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    getConfig()
      .then((data) => {
        if (active) setConfig(data);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [id, retryTick]);

  const handleCopy = async () => {
    if (!item) return;
    try {
      await navigator.clipboard.writeText(item.citation);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  const handleSourceClick = (url: string, position: number) => {
    if (!item) return;
    void trackClick({
      query: "",
      result_id: item.id,
      clicked_url: url,
      position,
      dwell_ms: Date.now() - mountedAt.current,
      session_id: getSessionId(),
    });
  };

  if (loading) return <DetailSkeleton />;

  if (error || !item) {
    return (
      <div className="container-page py-20">
        <div className="paper-panel mx-auto max-w-xl rounded-2xl p-8 text-center">
          <FileText size={28} className="mx-auto text-muted" />
          <h1 className="mt-4 font-serif text-2xl font-semibold">没有找到这份资料</h1>
          <p className="mt-2 text-sm leading-6 text-muted">{error || "该资源可能已被移除。"}</p>
          <div className="mt-6 flex justify-center gap-3">
            <button type="button" onClick={() => setRetryTick((value) => value + 1)} className="btn-ghost">
              <RefreshCw size={14} /> 重试
            </button>
            <Link href="/" className="btn-primary">
              <ArrowLeft size={15} /> 返回检索
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const weights = config?.weights ?? {
    authority: 0.35,
    freshness: 0.25,
    completeness: 0.2,
    availability: 0.2,
  };
  const dates = [
    { label: "发布日期", value: formatDate(item.published_at, "long") },
    { label: "最近更新", value: formatDate(item.updated_at, "long") },
    { label: "抓取时间", value: formatDateTime(item.fetched_at) },
  ];

  return (
    <div className="container-page py-9 sm:py-12">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs font-medium text-muted transition hover:text-moss"
      >
        <ArrowLeft size={14} /> 返回检索
      </Link>

      <div className="mt-7 flex flex-wrap items-center gap-2 text-[11px]">
        <span className="chip">
          <Layers3 size={12} /> {item.kind_label}
        </span>
        {item.difficulty ? <span className="chip">{item.difficulty}</span> : null}
        {item.need_login ? (
          <span className="inline-flex items-center gap-1 rounded-full border border-amber/30 bg-amber-50 px-2.5 py-1 font-medium text-amber">
            <LockKeyhole size={12} /> 需登录
          </span>
        ) : (
          <span className="chip">无需登录</span>
        )}
        <span className="chip">
          {item.has_fulltext ? "可直接获取全文" : "暂未确认全文"}
        </span>
      </div>

      <h1 className="mt-4 max-w-4xl text-balance font-serif text-3xl font-bold leading-tight tracking-tight text-ink sm:text-4xl">
        {item.title}
      </h1>
      <p className="mt-4 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted">
        <span>{item.source_display_name}</span>
        {item.venue ? (
          <>
            <span className="text-line">/</span>
            <span>{item.venue}</span>
          </>
        ) : null}
        {item.authors.length > 0 ? (
          <>
            <span className="text-line">/</span>
            <span className="inline-flex items-center gap-1">
              <Users size={13} /> {item.authors.join("、")}
            </span>
          </>
        ) : null}
      </p>

      <div className="mt-6 flex flex-wrap items-center gap-2.5">
        <a
          href={item.url}
          target="_blank"
          rel="noopener noreferrer"
          onClick={() => handleSourceClick(item.url, 1)}
          className="btn-primary"
        >
          回到原文 <ExternalLink size={15} />
        </a>
        <button type="button" onClick={handleCopy} className="btn-ghost">
          {copied ? <Check size={15} /> : <Copy size={15} />}
          {copied ? "已复制引用" : "复制 GB/T 7714 引用"}
        </button>
        <button
          type="button"
          onClick={() => {
            if (item.family_id) {
              window.location.href = `/?q=${encodeURIComponent(item.title.slice(0, 36))}`;
            }
          }}
          className="btn-ghost"
        >
          <RefreshCw size={14} /> 找相似资料
        </button>
      </div>

      <div className="mt-9 grid items-start gap-7 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="space-y-6">
          <section className="paper-panel rounded-2xl p-6">
            <p className="eyebrow">内容摘要</p>
            <p className="mt-4 whitespace-pre-line text-[15px] leading-7 text-ink/75">
              {item.summary || "该来源没有提供摘要。请点击“回到原文”，以原始页面为准。"}
            </p>
            {item.tags.length > 0 ? (
              <div className="mt-5 flex flex-wrap gap-1.5">
                {item.tags.map((tag) => (
                  <span key={tag} className="rounded-md bg-paper-deep/55 px-2 py-0.5 text-[11px] text-ink/55">
                    #{tag}
                  </span>
                ))}
              </div>
            ) : null}
          </section>

          <section className="paper-panel rounded-2xl p-6">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <p className="eyebrow">可信度解读</p>
                <h2 className="mt-2 font-serif text-2xl font-semibold">四个维度，各自有依据</h2>
                <p className="mt-2 max-w-xl text-sm leading-6 text-muted">
                  总分 {item.score.trust.toFixed(2)} / 1.00。评分为来源与内容形态的启发式评估，
                  可由标注样本校准，不判定内容真伪。
                </p>
              </div>
              <TrustBadge score={item.score.trust} showScore={false} />
            </div>
            <div className="mt-6 grid gap-6 sm:grid-cols-[minmax(0,1fr)_220px]">
              <div>
                <ScoreBars score={item.score} />
                <p className="mt-4 rounded-xl border border-line/70 bg-paper/60 p-3 text-[11px] leading-5 text-muted">
                  当前权重：来源权威 {scoreToPercent(weights.authority)}% · 时效{" "}
                  {scoreToPercent(weights.freshness)}% · 完整度{" "}
                  {scoreToPercent(weights.completeness)}% · 可得性{" "}
                  {scoreToPercent(weights.availability)}%。
                  {config ? ` 排序融合权重为相关度 ${scoreToPercent(config.relevance_weight)}%、可信度 ${scoreToPercent(config.trust_weight)}%。` : ""}
                </p>
              </div>
              <div className="rounded-2xl border border-line/60 bg-paper/40 p-2">
                <ScoreRadar score={item.score} />
              </div>
            </div>
          </section>

          <section className="paper-panel rounded-2xl p-6">
            <p className="eyebrow">可信度说明</p>
            <ul className="mt-3 space-y-2.5">
              {item.notes.map((note, index) => (
                <li key={`${note}-${index}`} className="flex gap-2.5 text-sm leading-6 text-ink/70">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-moss/60" />
                  {note}
                </li>
              ))}
            </ul>
            <p className="mt-4 flex items-start gap-2 border-t border-line/70 pt-4 text-xs leading-5 text-muted">
              <Info size={14} className="mt-0.5 shrink-0" />
              想看评分如何得出、哪些维度可能不准？请阅读
              <Link href="/about" className="link-quiet">
                方法与边界
              </Link>
              。
            </p>
          </section>

          <section className="paper-panel rounded-2xl p-6">
            <p className="eyebrow">同一条资料的来源版本</p>
            <div className="mt-4 space-y-3">
              {item.sources.map((source, index) => (
                <a
                  key={source.resource_id}
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  onClick={() => handleSourceClick(source.url, index + 1)}
                  className="group flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line/70 bg-paper/45 p-4 transition hover:border-moss/40 hover:bg-mosslight/30"
                >
                  <div className="min-w-0">
                    <p className="flex flex-wrap items-center gap-2 text-sm font-semibold text-ink">
                      {source.display_name}
                      {source.is_primary ? (
                        <span className="rounded-full bg-mosslight px-2 py-0.5 text-[10px] font-medium text-moss-dark">
                          主条目
                        </span>
                      ) : null}
                    </p>
                    <p className="mt-1 text-xs text-muted">
                      {formatDate(source.published_at || source.updated_at)}
                      {source.has_fulltext ? " · 可获取全文" : " · 全文待确认"}
                      {source.need_login ? " · 需登录" : ""}
                    </p>
                  </div>
                  <span className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-moss">
                    打开原来源 <ExternalLink size={13} />
                  </span>
                </a>
              ))}
            </div>
            <p className="mt-4 text-xs leading-5 text-muted">
              同一份资料的不同来源按标题相似度、内容指纹与向量相似度合并。若合并有误或漏合，
              结果仍保留每个来源的独立链接，方便人工判断。
            </p>
          </section>

          <section className="paper-panel rounded-2xl p-6">
            <p className="eyebrow">引用信息</p>
            <blockquote className="mt-3 rounded-xl border-l-2 border-moss/50 bg-paper/50 px-4 py-3 font-serif text-sm leading-7 text-ink/75">
              {item.citation}
            </blockquote>
            <p className="mt-3 text-[11px] leading-5 text-muted">
              按 GB/T 7714-2015 在线资源格式生成；引用前请核对作者、题名、年份与原始链接。
            </p>
          </section>
        </div>

        <aside className="space-y-5 lg:sticky lg:top-24">
          <div className="paper-panel rounded-2xl p-5">
            <p className="eyebrow">条目信息</p>
            <dl className="mt-4 space-y-3 text-sm">
              {dates.map((entry) => (
                <div key={entry.label} className="flex items-start justify-between gap-3">
                  <dt className="text-muted">{entry.label}</dt>
                  <dd className="text-right text-ink/75">{entry.value}</dd>
                </div>
              ))}
              <div className="flex items-start justify-between gap-3">
                <dt className="text-muted">主来源</dt>
                <dd className="text-right text-ink/75">{item.source_display_name}</dd>
              </div>
              <div className="flex items-start justify-between gap-3">
                <dt className="text-muted">资源类型</dt>
                <dd className="text-right text-ink/75">{item.resource_type}</dd>
              </div>
              {item.lang ? (
                <div className="flex items-start justify-between gap-3">
                  <dt className="text-muted">语言</dt>
                  <dd className="text-right uppercase text-ink/75">{item.lang}</dd>
                </div>
              ) : null}
              <div className="flex items-start justify-between gap-3">
                <dt className="text-muted">版本族</dt>
                <dd className="text-right text-ink/75">{item.member_count} 个来源</dd>
              </div>
              {item.doi ? (
                <div className="flex items-start justify-between gap-3">
                  <dt className="text-muted">DOI</dt>
                  <dd className="break-all text-right font-mono text-[11px] text-ink/75">
                    {item.doi}
                  </dd>
                </div>
              ) : null}
              {item.kind === "paper" ? (
                <div className="flex items-start justify-between gap-3">
                  <dt className="text-muted">被引次数</dt>
                  <dd className="text-right text-ink/75">{item.citation_count}</dd>
                </div>
              ) : null}
              {item.kind === "contest" && item.stars > 0 ? (
                <div className="flex items-start justify-between gap-3">
                  <dt className="text-muted">Star</dt>
                  <dd className="text-right text-ink/75">{item.stars}</dd>
                </div>
              ) : null}
            </dl>
          </div>

          <div className="rounded-2xl border border-moss/20 bg-mosslight/50 p-5">
            <p className="inline-flex items-center gap-2 text-sm font-semibold text-moss-dark">
              <Clock3 size={15} /> 为什么保留抓取时间？
            </p>
            <p className="mt-2 text-xs leading-5 text-ink/65">
              网页与接口会变化。保存抓取时间，是为了说明这条元数据是在什么时候看到的，
              方便你判断信息是否仍然有效。
            </p>
          </div>

          <Link
            href="/sources"
            className="flex items-center justify-between rounded-2xl border border-line/70 bg-[#fbf8f1]/70 p-4 text-sm font-medium text-ink/70 transition hover:border-moss/40 hover:text-moss-dark"
          >
            查看 9 个数据源的接入档案 <ExternalLink size={14} />
          </Link>
        </aside>
      </div>
    </div>
  );
}

