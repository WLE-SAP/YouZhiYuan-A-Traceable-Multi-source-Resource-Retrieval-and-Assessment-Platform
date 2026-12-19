"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  ChevronLeft,
  ChevronRight,
  FlaskConical,
  Info,
  Layers3,
  Loader2,
  RotateCcw,
  Search,
  SlidersHorizontal,
  Sparkles,
  Trophy,
  X,
} from "lucide-react";

import { ResultCard } from "@/components/result-card";
import { getScenes, getStats, searchResources } from "@/lib/api";
import {
  KIND_OPTIONS,
  SCENE_FALLBACKS,
  SUGGESTED_QUERIES,
  SOURCE_OPTIONS,
} from "@/lib/constants";
import { formatNumber } from "@/lib/format";
import type { SceneInfo, SearchResponse, StatsInfo } from "@/lib/types";

const PAGE_SIZE = 12;

function SceneIcon({ id }: { id: string }) {
  if (id === "course_review") return <BookOpen size={15} />;
  if (id === "contest_prep") return <Trophy size={15} />;
  return <FlaskConical size={15} />;
}

function toBool(value: string | null): boolean {
  return value === "true";
}

export function SearchExperience() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const queryKey = searchParams.toString();

  const q = searchParams.get("q") ?? "";
  const kind = searchParams.get("kind") ?? "";
  const source = searchParams.get("source") ?? "";
  const hasFulltext = toBool(searchParams.get("has_fulltext"));
  const noLogin = searchParams.get("need_login") === "false";
  const sinceYears = searchParams.get("since_years") ?? "";
  const sort = searchParams.get("sort") ?? "hybrid";
  const scene = searchParams.get("scene") ?? "";
  const offset = Math.max(0, Number.parseInt(searchParams.get("offset") ?? "0", 10) || 0);

  const [draft, setDraft] = useState(q);
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scenes, setScenes] = useState<SceneInfo[]>(SCENE_FALLBACKS);
  const [stats, setStats] = useState<StatsInfo | null>(null);
  const [retryTick, setRetryTick] = useState(0);
  const requestRef = useRef(0);

  useEffect(() => {
    setDraft(q);
  }, [q]);

  useEffect(() => {
    let active = true;
    getScenes()
      .then((data) => {
        if (active && data.length > 0) setScenes(data);
      })
      .catch(() => undefined);
    getStats()
      .then((data) => {
        if (active) setStats(data);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const requestId = ++requestRef.current;
    setLoading(true);
    setError(null);
    setResult(null);
    searchResources({
      q,
      kind: kind || undefined,
      source: source || undefined,
      need_login: noLogin ? false : undefined,
      has_fulltext: hasFulltext ? true : undefined,
      since_years: sinceYears ? Number(sinceYears) : undefined,
      sort,
      scene: scene || undefined,
      offset,
      limit: PAGE_SIZE,
    })
      .then((data) => {
        if (requestId !== requestRef.current) return;
        setResult(data);
      })
      .catch((reason: unknown) => {
        if (requestId !== requestRef.current) return;
        setError(reason instanceof Error ? reason.message : "检索失败，请稍后再试。");
      })
      .finally(() => {
        if (requestId === requestRef.current) setLoading(false);
      });
  }, [queryKey, q, kind, source, hasFulltext, noLogin, sinceYears, sort, scene, offset, retryTick]);

  const currentScene = useMemo(
    () => scenes.find((entry) => entry.id === scene) ?? null,
    [scenes, scene],
  );

  const updateParams = (patch: Record<string, string | number | boolean | null | undefined>) => {
    const next = new URLSearchParams(searchParams.toString());
    for (const [key, value] of Object.entries(patch)) {
      if (value === null || value === undefined || value === "") next.delete(key);
      else next.set(key, String(value));
    }
    if (!("offset" in patch)) next.delete("offset");
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  const submitSearch = (event: FormEvent) => {
    event.preventDefault();
    updateParams({ q: draft.trim() || null, offset: null });
  };

  const applyScene = (preset: SceneInfo) => {
    const next = new URLSearchParams(searchParams.toString());
    for (const key of [
      "scene",
      "kind",
      "since_years",
      "has_fulltext",
      "need_login",
      "source",
      "sort",
      "offset",
    ]) {
      next.delete(key);
    }
    next.set("scene", preset.id);
    for (const [key, value] of Object.entries(preset.params)) {
      next.set(key, String(value));
    }
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  const resetFilters = () => {
    const next = new URLSearchParams();
    if (q) next.set("q", q);
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  const updateFilter = (patch: Record<string, string | number | boolean | null | undefined>) => {
    updateParams({ ...patch, scene: null });
  };

  const sceneFallback = SCENES_LABELS[scene] ?? scene;
  const sourceCount = stats ? Object.keys(stats.sources).length : 9;

  return (
    <>
      <section className="relative overflow-hidden border-b border-line/70">
        <div className="pointer-events-none absolute -right-36 -top-32 h-[440px] w-[440px] rounded-full border border-moss/15 bg-mosslight/35 blur-2xl" />
        <div className="pointer-events-none absolute right-24 top-16 hidden h-52 w-52 rotate-6 rounded-[28px] border border-rust/15 bg-[#fbf8f1]/65 shadow-paper lg:block">
          <div className="m-5 border border-line/60 p-4">
            <p className="text-[10px] uppercase tracking-[0.22em] text-muted">Traceable / Selected</p>
            <p className="mt-5 font-serif text-3xl leading-tight text-ink/60">来源</p>
            <p className="mt-1 font-serif text-3xl leading-tight text-moss/70">可查</p>
            <div className="mt-6 h-px bg-line" />
            <p className="mt-3 text-[10px] leading-5 text-muted">
              每条结果都保留原始链接、抓取时间与可信度说明。
            </p>
          </div>
        </div>

        <div className="container-page relative pb-10 pt-12 sm:pt-16">
          <div className="flex flex-wrap items-center gap-2">
            <span className="eyebrow">YouZhiYuan · Traceable Research</span>
            <span className="chip">2026 雏雁计划</span>
          </div>
          <h1 className="mt-5 max-w-3xl text-balance font-serif text-[38px] font-bold leading-[1.16] tracking-tight text-ink sm:text-5xl lg:text-[56px]">
            把散落在各处的资料，
            <span className="block text-moss">收进一个可核查的答案里。</span>
          </h1>
          <p className="mt-5 max-w-2xl text-[15px] leading-7 text-ink/65">
            一次检索，跨平台找到课程、竞赛与文献；同一份资料的多个来源被合并呈现，
            每条结果都说明来源、时效与可得性，并保留回到原文的链接。
          </p>

          <form onSubmit={submitSearch} className="relative mt-8 max-w-3xl" role="search">
            <div className="flex items-center gap-2 rounded-2xl border border-line bg-[#fbf8f1] p-2 shadow-paper transition focus-within:border-moss/50 focus-within:ring-4 focus-within:ring-mosslight/60">
              <Search size={19} className="ml-2 shrink-0 text-muted" aria-hidden="true" />
              <input
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                placeholder="搜索课程、竞赛或论文，例如：信息检索、机器学习、Python"
                className="min-w-0 flex-1 bg-transparent px-1 py-2.5 text-[15px] text-ink outline-none"
                aria-label="检索词"
                autoComplete="off"
              />
              {draft ? (
                <button
                  type="button"
                  onClick={() => setDraft("")}
                  className="rounded-full p-2 text-muted transition hover:bg-paper-deep hover:text-ink"
                  aria-label="清空检索词"
                >
                  <X size={16} />
                </button>
              ) : null}
              <button type="submit" className="btn-primary shrink-0 rounded-xl px-5">
                检索
              </button>
            </div>
          </form>

          <div className="mt-4 flex flex-wrap items-center gap-2">
            <span className="text-xs text-muted">试试</span>
            {SUGGESTED_QUERIES.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => updateParams({ q: suggestion, offset: null })}
                className="rounded-full border border-line/80 bg-[#fbf8f1]/60 px-3 py-1 text-xs text-ink/60 transition hover:border-moss/40 hover:text-moss-dark"
              >
                {suggestion}
              </button>
            ))}
          </div>

          <div className="mt-7 flex flex-wrap items-center gap-2.5">
            <span className="mr-1 inline-flex items-center gap-1.5 text-xs font-medium text-muted">
              <Sparkles size={14} /> 场景模板
            </span>
            {scenes.map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => applyScene(preset)}
                title={preset.description}
                className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-2 text-xs font-semibold transition ${
                  scene === preset.id
                    ? "border-moss bg-moss text-paper"
                    : "border-line bg-[#fbf8f1]/70 text-ink/65 hover:border-moss/40 hover:text-moss-dark"
                }`}
              >
                <SceneIcon id={preset.id} />
                {preset.label}
              </button>
            ))}
          </div>

          <div className="mt-9 grid max-w-2xl grid-cols-3 gap-3 text-left">
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold text-ink">
                {stats ? formatNumber(stats.resources) : "—"}
              </p>
              <p className="mt-1 text-[11px] text-muted">已收录元数据</p>
            </div>
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold text-ink">{sourceCount}</p>
              <p className="mt-1 text-[11px] text-muted">公开数据源</p>
            </div>
            <div className="border-l border-moss/30 pl-3">
              <p className="font-serif text-2xl font-semibold text-ink">
                {stats ? formatNumber(stats.families) : "—"}
              </p>
              <p className="mt-1 text-[11px] text-muted">合并后的版本族</p>
            </div>
          </div>
        </div>
      </section>

      <section id="results" className="container-page py-10 sm:py-12">
        <div className="grid items-start gap-8 lg:grid-cols-[236px_minmax(0,1fr)]">
          <aside className="lg:sticky lg:top-24">
            <div className="paper-panel rounded-2xl p-5">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-2 font-serif text-lg font-semibold">
                  <SlidersHorizontal size={16} className="text-moss" />
                  筛选
                </h2>
                <button
                  type="button"
                  onClick={resetFilters}
                  className="inline-flex items-center gap-1 text-[11px] text-muted transition hover:text-moss"
                >
                  <RotateCcw size={12} /> 重置
                </button>
              </div>

              <div className="mt-5">
                <p className="eyebrow">资源类别</p>
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {KIND_OPTIONS.map((option) => (
                    <button
                      key={option.value || "all"}
                      type="button"
                      onClick={() => updateFilter({ kind: option.value || null })}
                      className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                        kind === option.value
                          ? "border-moss bg-moss text-paper"
                          : "border-line bg-[#fbf8f1] text-ink/65 hover:border-moss/40"
                      }`}
                    >
                      {option.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="mt-5">
                <label htmlFor="source-filter" className="eyebrow">
                  来源
                </label>
                <select
                  id="source-filter"
                  value={source}
                  onChange={(event) => updateFilter({ source: event.target.value || null })}
                  className="field mt-2"
                >
                  <option value="">全部来源</option>
                  {SOURCE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="mt-5">
                <label htmlFor="since-filter" className="eyebrow">
                  发布时间
                </label>
                <select
                  id="since-filter"
                  value={sinceYears}
                  onChange={(event) =>
                    updateFilter({ since_years: event.target.value || null })
                  }
                  className="field mt-2"
                >
                  <option value="">不限时间</option>
                  <option value="1">近 1 年</option>
                  <option value="3">近 3 年</option>
                  <option value="5">近 5 年</option>
                </select>
              </div>

              <div className="mt-5 space-y-2.5">
                <p className="eyebrow">可得性</p>
                <label className="flex cursor-pointer items-center gap-2.5 text-sm text-ink/70">
                  <input
                    type="checkbox"
                    checked={hasFulltext}
                    onChange={(event) =>
                      updateFilter({ has_fulltext: event.target.checked ? true : null })
                    }
                    className="h-4 w-4 accent-[#1f6b58]"
                  />
                  可直接获取全文
                </label>
                <label className="flex cursor-pointer items-center gap-2.5 text-sm text-ink/70">
                  <input
                    type="checkbox"
                    checked={noLogin}
                    onChange={(event) =>
                      updateFilter({ need_login: event.target.checked ? false : null })
                    }
                    className="h-4 w-4 accent-[#1f6b58]"
                  />
                  无需登录
                </label>
              </div>

              <div className="mt-5">
                <label htmlFor="sort-filter" className="eyebrow">
                  排序
                </label>
                <select
                  id="sort-filter"
                  value={sort}
                  onChange={(event) => updateParams({ sort: event.target.value })}
                  className="field mt-2"
                >
                  <option value="hybrid">相关度 + 可信度</option>
                  <option value="relevance">仅看相关度</option>
                  <option value="trust">仅看可信度</option>
                  <option value="newest">最新发布</option>
                </select>
              </div>

              <div className="mt-5 rounded-xl border border-line/70 bg-paper/60 p-3 text-[11px] leading-5 text-muted">
                <p className="inline-flex items-center gap-1.5 font-semibold text-ink/65">
                  <Info size={13} /> 怎么读结果
                </p>
                <p className="mt-1.5">
                  四维评分衡量来源与内容形态，不代表内容一定正确。请点“回到原文”核对。
                </p>
              </div>
            </div>
          </aside>

          <div>
            <div className="flex flex-wrap items-end justify-between gap-4 border-b border-line pb-5">
              <div>
                <p className="eyebrow">检索结果</p>
                <h2 className="mt-2 font-serif text-2xl font-semibold text-ink sm:text-[28px]">
                  {q ? `“${q}”` : currentScene?.label ?? (scene ? sceneFallback : "全部资源")}
                </h2>
                <p className="mt-2 text-xs text-muted">
                  {result
                    ? `找到 ${result.total} 个版本族，响应 ${result.took_ms.toFixed(0)} ms`
                    : loading
                      ? "正在检索多个公开来源…"
                      : "—"}
                  {result && result.scene ? ` · 场景模板：${currentScene?.label ?? result.scene}` : ""}
                </p>
              </div>
              {scene ? (
                <button
                  type="button"
                  onClick={() => updateParams({ scene: null, offset: null })}
                  className="chip border-moss/30 bg-mosslight/70 text-moss-dark"
                  title="只退出场景模板，保留当前筛选"
                >
                  <Layers3 size={12} /> {currentScene?.label ?? sceneFallback}
                  <X size={12} />
                </button>
              ) : null}
            </div>

            {loading ? (
              <div className="mt-6 space-y-4" aria-busy="true" aria-label="正在加载">
                {[0, 1, 2].map((index) => (
                  <div key={index} className="paper-panel rounded-2xl p-6">
                    <div className="skeleton h-5 w-28 rounded-full" />
                    <div className="skeleton mt-4 h-7 w-4/5 rounded-md" />
                    <div className="skeleton mt-3 h-4 w-full rounded-md" />
                    <div className="skeleton mt-2 h-4 w-11/12 rounded-md" />
                    <div className="mt-5 flex gap-3">
                      <div className="skeleton h-9 w-28 rounded-full" />
                      <div className="skeleton h-9 w-36 rounded-full" />
                    </div>
                  </div>
                ))}
                <p className="flex items-center justify-center gap-2 pt-2 text-xs text-muted">
                  <Loader2 size={14} className="animate-spin" /> 正在整理跨源结果
                </p>
              </div>
            ) : error ? (
              <div className="paper-panel mt-6 rounded-2xl p-8 text-center">
                <AlertTriangle size={26} className="mx-auto text-rust" />
                <p className="mt-4 font-serif text-lg font-semibold">暂时没能拿到结果</p>
                <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted">{error}</p>
                <button
                  type="button"
                  className="btn-primary mt-5"
                  onClick={() => setRetryTick((value) => value + 1)}
                >
                  再试一次
                </button>
              </div>
            ) : result && result.items.length > 0 ? (
              <>
                <div className="mt-6 space-y-4">
                  {result.items.map((item, index) => (
                    <ResultCard
                      key={item.id}
                      item={item}
                      query={q}
                      position={offset + index + 1}
                    />
                  ))}
                </div>

                {result.total > result.page_size ? (
                  <div className="mt-7 flex items-center justify-between gap-3">
                    <button
                      type="button"
                      disabled={offset <= 0}
                      onClick={() => updateParams({ offset: Math.max(0, offset - PAGE_SIZE) || null })}
                      className="btn-ghost disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      <ChevronLeft size={15} /> 上一页
                    </button>
                    <p className="text-xs text-muted">
                      第 {Math.floor(offset / PAGE_SIZE) + 1} /{" "}
                      {Math.ceil(result.total / PAGE_SIZE)} 页
                    </p>
                    <button
                      type="button"
                      disabled={offset + PAGE_SIZE >= result.total}
                      onClick={() => updateParams({ offset: offset + PAGE_SIZE })}
                      className="btn-ghost disabled:cursor-not-allowed disabled:opacity-40"
                    >
                      下一页 <ChevronRight size={15} />
                    </button>
                  </div>
                ) : null}

                <p className="mt-8 text-center text-[11px] leading-5 text-muted">
                  所有结果均来自公开接口或公开页面元数据，点击任意来源可回到原始页面核对。
                </p>
              </>
            ) : (
              <div className="paper-panel mt-6 rounded-2xl p-9 text-center">
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-paper-deep/70 text-muted">
                  <Search size={20} />
                </div>
                <p className="mt-4 font-serif text-xl font-semibold">没有找到匹配的资料</p>
                <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-muted">
                  {q
                    ? "试试更短的关键词，或放宽类别、来源与时间筛选。"
                    : "当前筛选条件下没有资料，可以重置筛选或换一个关键词。"}
                </p>
                <div className="mt-5 flex flex-wrap justify-center gap-2">
                  {SUGGESTED_QUERIES.slice(0, 4).map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => updateParams({ q: suggestion, offset: null })}
                      className="chip hover:border-moss/40 hover:text-moss-dark"
                    >
                      {suggestion}
                    </button>
                  ))}
                </div>
                <button type="button" onClick={resetFilters} className="btn-ghost mt-5">
                  <RotateCcw size={14} /> 清除筛选
                </button>
              </div>
            )}
          </div>
        </div>
      </section>
    </>
  );
}

const SCENES_LABELS: Record<string, string> = {
  course_review: "课程复习",
  contest_prep: "竞赛备赛",
  research_intro: "入门科研",
};

