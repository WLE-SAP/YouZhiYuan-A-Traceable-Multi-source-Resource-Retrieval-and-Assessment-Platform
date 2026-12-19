"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  BookOpen,
  Check,
  Clock3,
  Copy,
  ExternalLink,
  FileText,
  LockKeyhole,
  Trophy,
  Users,
} from "lucide-react";

import { trackClick } from "@/lib/api";
import { formatDate, scoreToPercent, sourceNames } from "@/lib/format";
import type { SearchItem } from "@/lib/types";
import { ScoreBars } from "@/components/score-bars";
import { TrustBadge } from "@/components/trust-badge";

interface ResultCardProps {
  item: SearchItem;
  query: string;
  position: number;
}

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

function KindIcon({ kind }: { kind: string }) {
  if (kind === "course") return <BookOpen size={14} />;
  if (kind === "contest") return <Trophy size={14} />;
  return <FileText size={14} />;
}

export function ResultCard({ item, query, position }: ResultCardProps) {
  const [copied, setCopied] = useState(false);
  const mountedAt = useRef(Date.now());

  useEffect(() => {
    mountedAt.current = Date.now();
  }, [item.id]);

  const handleOriginalClick = () => {
    void trackClick({
      query,
      result_id: item.id,
      clicked_url: item.url,
      position,
      dwell_ms: Date.now() - mountedAt.current,
      session_id: getSessionId(),
    });
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(item.citation);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  const distinctSources = Array.from(new Set(item.sources.map((source) => source.source)));

  return (
    <article
      className="paper-panel animate-fade-up rounded-2xl p-5 transition duration-300 hover:-translate-y-0.5 hover:shadow-lift sm:p-6"
      style={{ animationDelay: `${Math.min((position - 1) * 45, 220)}ms` }}
    >
      <div className="flex flex-col gap-6 md:flex-row">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <span className="chip">
              <KindIcon kind={item.kind} />
              {item.kind_label}
            </span>
            {item.difficulty ? <span className="chip">{item.difficulty}</span> : null}
            {item.need_login ? (
              <span className="inline-flex items-center gap-1 rounded-full border border-amber/30 bg-amber-50 px-2.5 py-1 text-[11px] font-medium text-amber">
                <LockKeyhole size={12} /> 需登录
              </span>
            ) : (
              <span className="chip">无需登录</span>
            )}
            <span className="inline-flex items-center gap-1 text-muted">
              <Clock3 size={12} />
              {formatDate(item.published_at || item.updated_at)}
            </span>
          </div>

          <Link
            href={`/item/${item.id}`}
            className="mt-3 block font-serif text-xl font-bold leading-snug text-ink decoration-moss/25 decoration-2 underline-offset-4 transition hover:text-moss-dark hover:underline sm:text-[22px]"
          >
            {item.title}
          </Link>

          <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted">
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
                  <Users size={12} />
                  {item.authors.slice(0, 2).join("、")}
                  {item.authors.length > 2 ? " 等" : ""}
                </span>
              </>
            ) : null}
          </p>

          <p className="mt-4 text-sm leading-6 text-ink/70">
            {item.summary || "暂无摘要，建议回到原始页面查看完整内容。"}
          </p>

          {item.tags.length > 0 ? (
            <div className="mt-4 flex flex-wrap gap-1.5">
              {item.tags.slice(0, 6).map((tag) => (
                <span
                  key={tag}
                  className="rounded-md bg-paper-deep/55 px-2 py-0.5 text-[11px] text-ink/55"
                >
                  #{tag}
                </span>
              ))}
            </div>
          ) : null}

          <div className="mt-5 rounded-xl border border-line/70 bg-paper/60 p-3.5">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-muted">
              可信度说明
            </p>
            <ul className="mt-2 space-y-1.5">
              {item.notes.map((note, index) => (
                <li key={`${note}-${index}`} className="flex gap-2 text-xs leading-5 text-ink/65">
                  <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-moss/60" />
                  <span>{note}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            {item.sources.map((source) => (
              <a
                key={source.resource_id}
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                onClick={handleOriginalClick}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] transition ${
                  source.is_primary
                    ? "border-moss/30 bg-mosslight/70 text-moss-dark"
                    : "border-line bg-[#fbf8f1] text-ink/60 hover:border-moss/40"
                }`}
                title={`在 ${source.display_name} 打开原始页面`}
              >
                {source.display_name}
                <ExternalLink size={10} />
              </a>
            ))}
            {item.member_count > 1 ? (
              <span className="text-[11px] text-muted">
                合并 {item.member_count} 个来源版本
              </span>
            ) : null}
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-2.5">
            <a
              href={item.url}
              target="_blank"
              rel="noopener noreferrer"
              onClick={handleOriginalClick}
              className="btn-primary"
            >
              回到原文
              <ExternalLink size={15} />
            </a>
            <button type="button" onClick={handleCopy} className="btn-ghost">
              {copied ? <Check size={15} /> : <Copy size={15} />}
              {copied ? "已复制引用" : "复制 GB/T 7714 引用"}
            </button>
            <Link
              href={`/item/${item.id}`}
              className="ml-auto inline-flex items-center gap-1 text-xs font-medium text-moss hover:text-moss-dark"
            >
              查看版本族与完整评分
              <ExternalLink size={12} />
            </Link>
          </div>
        </div>

        <aside className="w-full shrink-0 md:w-[218px]">
          <div className="rounded-2xl border border-line/70 bg-paper/65 p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="eyebrow">可信度</p>
              <span className="font-mono text-[11px] text-muted">
                {scoreToPercent(item.score.trust)}/100
              </span>
            </div>
            <div className="mt-3">
              <TrustBadge score={item.score.trust} showScore={false} />
            </div>
            <p className="mt-2 text-[11px] leading-5 text-muted">
              相关度 {scoreToPercent(item.score.relevance)} · 最终排序分{" "}
              {item.score.final.toFixed(2)}
            </p>
            <div className="mt-4">
              <ScoreBars score={item.score} compact />
            </div>
            <p className="mt-4 border-t border-line/70 pt-3 text-[10px] leading-4 text-muted">
              {distinctSources.length > 1
                ? `同一资料在 ${distinctSources.length} 个来源出现，已合并展示。`
                : "来源、时效、完整度与可得性分维度评分。"}
            </p>
            <p className="mt-1 truncate text-[10px] text-muted/80" title={sourceNames(item.sources)}>
              {sourceNames(item.sources)}
            </p>
          </div>
        </aside>
      </div>
    </article>
  );
}

