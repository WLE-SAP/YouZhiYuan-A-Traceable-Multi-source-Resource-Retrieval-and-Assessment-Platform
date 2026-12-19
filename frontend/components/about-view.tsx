"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  CircleDot,
  Layers3,
  Scale,
  ShieldAlert,
} from "lucide-react";

import { getConfig, getEventStats, getStats } from "@/lib/api";
import { SCORE_DIMENSIONS } from "@/lib/constants";
import { formatNumber, scoreToPercent } from "@/lib/format";
import type { ConfigInfo, EventStats, StatsInfo } from "@/lib/types";

const DEFAULT_CONFIG: ConfigInfo = {
  app_name: "邮知源",
  app_version: "0.1.0",
  weights: { authority: 0.35, freshness: 0.25, completeness: 0.2, availability: 0.2 },
  relevance_weight: 0.55,
  trust_weight: 0.45,
  freshness_bands: [
    [180, 1.0],
    [365, 0.8],
    [730, 0.5],
    [1825, 0.25],
  ],
  embedding_backend: "hash",
  title_similarity_threshold: 90,
  simhash_hamming_threshold: 3,
  vector_similarity_threshold: 0.88,
  disclaimer: "系统评估来源与内容形态，不判定内容本身的真伪。",
};

const DIMENSION_NOTES = [
  "判断问题：这个来源本身是否值得优先查看？",
  "判断问题：这份资料是新的，还是可能已经过时？",
  "判断问题：标题、摘要、作者与出处是否齐全？",
  "判断问题：读者能不能直接点到原文或全文？",
];

export function AboutView() {
  const [config, setConfig] = useState<ConfigInfo>(DEFAULT_CONFIG);
  const [stats, setStats] = useState<StatsInfo | null>(null);
  const [events, setEvents] = useState<EventStats | null>(null);

  useEffect(() => {
    let active = true;
    getConfig()
      .then((data) => {
        if (active) setConfig(data);
      })
      .catch(() => undefined);
    getStats()
      .then((data) => {
        if (active) setStats(data);
      })
      .catch(() => undefined);
    getEventStats()
      .then((data) => {
        if (active) setEvents(data);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <section className="relative overflow-hidden border-b border-line/70">
        <div className="pointer-events-none absolute -right-20 -top-24 h-96 w-96 rounded-full border border-rust/10 bg-[#efe7d9]/60 blur-2xl" />
        <div className="container-page relative pb-10 pt-12 sm:pt-16">
          <p className="eyebrow">Method & Limits</p>
          <h1 className="mt-4 max-w-4xl text-balance font-serif text-4xl font-bold leading-tight tracking-tight sm:text-5xl">
            一套有限
            <span className="text-moss">而诚实</span>
            的评估。
          </h1>
          <p className="mt-5 max-w-2xl text-[15px] leading-7 text-ink/65">
            我们不宣称能判断内容真假。邮知源做的是把“这些资料分别来自哪里、有多新、完整不完整、能不能直接拿到”
            变成可比较、可解释、可核查的信息，把判断权交还给读者。
          </p>
        </div>
      </section>

      <div className="container-page py-10 sm:py-12">
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_300px]">
          <div className="prose-editorial min-w-0">
            <section className="paper-panel rounded-2xl p-6 sm:p-8">
              <p className="eyebrow">01 · 从网页到资源条目</p>
              <h2 className="!mt-3 font-serif text-2xl font-semibold">统一入口，不是另一个搜索引擎</h2>
              <p>
                一次检索会同时查询多个公开数据源，把不同站点的字段归一到同一套资源条目：
                标题、来源、类别、作者、时间、可得性、摘要与原始链接。用户先看到一份结构化的候选清单，
                再决定读什么，而不是在几十个标签页之间来回切换。
              </p>
              <div className="mt-5 grid gap-3 sm:grid-cols-3">
                {[
                  ["课程", "开放课程、学习项目与公开资料"],
                  ["竞赛", "算法竞赛、黑客松与开源备赛项目"],
                  ["文献", "论文元数据、开放获取状态与摘要"],
                ].map(([title, text]) => (
                  <div key={title} className="rounded-xl border border-line/70 bg-paper/50 p-4">
                    <p className="font-serif text-lg font-semibold text-ink">{title}</p>
                    <p className="mt-1 text-xs leading-5 text-muted">{text}</p>
                  </div>
                ))}
              </div>
            </section>

            <section className="paper-panel mt-6 rounded-2xl p-6 sm:p-8">
              <p className="eyebrow">02 · 四个维度</p>
              <h2 className="!mt-3 font-serif text-2xl font-semibold">可信度不是一个黑箱分数</h2>
              <p>
                每条结果都拆成四个可解释的维度分别评分，再按当前配置混合为一个可信度总分。
                分数只反映来源与内容形态，不评价内容的学术正确性。
              </p>
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {SCORE_DIMENSIONS.map((dimension, index) => (
                  <div key={dimension.key} className="rounded-xl border border-line/70 bg-paper/45 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-ink">{dimension.label}</p>
                      <span className="font-mono text-xs text-moss">
                        {scoreToPercent(config.weights[dimension.key] || 0)}%
                      </span>
                    </div>
                    <p className="mt-2 text-xs leading-5 text-muted">{dimension.hint}</p>
                    <p className="mt-2 text-[11px] leading-5 text-ink/55">{DIMENSION_NOTES[index]}</p>
                  </div>
                ))}
              </div>
              <div className="mt-5 rounded-xl border border-moss/20 bg-mosslight/45 p-4 text-xs leading-6 text-ink/70">
                <p className="font-semibold text-moss-dark">当前综合可信度公式</p>
                <p className="mt-1 font-mono text-[11px]">
                  trust = {config.weights.authority?.toFixed(2) ?? "0.35"}·authority +{" "}
                  {config.weights.freshness?.toFixed(2) ?? "0.25"}·freshness +{" "}
                  {config.weights.completeness?.toFixed(2) ?? "0.20"}·completeness +{" "}
                  {config.weights.availability?.toFixed(2) ?? "0.20"}·availability
                </p>
                <p className="mt-2">
                  权重保存在配置文件中，可用人工标注集重新校准；本页面展示的是当前运行配置，不是写死在代码里的结论。
                </p>
              </div>
            </section>

            <section className="paper-panel mt-6 rounded-2xl p-6 sm:p-8">
              <p className="eyebrow">03 · 排序</p>
              <h2 className="!mt-3 font-serif text-2xl font-semibold">先相关，再可信，也可以只看一边</h2>
              <p>
                默认排序将检索相关度与可信度加权融合，并在界面上同时保留“纯相关度”“纯可信度”“最新发布”三种对照方式。
                这样做的目的不是替用户决定，而是让排序逻辑可比较、可被质疑。
              </p>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-line/70 bg-paper/45 p-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">默认融合</p>
                  <p className="mt-2 font-mono text-sm text-moss-dark">
                    {scoreToPercent(config.relevance_weight)}% 相关度 +{" "}
                    {scoreToPercent(config.trust_weight)}% 可信度
                  </p>
                  <p className="mt-2 text-xs leading-5 text-muted">更适合“找一份能用的资料”的日常检索。</p>
                </div>
                <div className="rounded-xl border border-line/70 bg-paper/45 p-4">
                  <p className="text-xs font-semibold uppercase tracking-[0.16em] text-muted">对照方式</p>
                  <p className="mt-2 text-sm text-ink/75">纯相关度 / 纯可信度 / 最新发布</p>
                  <p className="mt-2 text-xs leading-5 text-muted">
                    在界面上可以直接切换，对同一组结果做横向比较。
                  </p>
                </div>
              </div>
              <p className="mt-4 text-xs leading-5 text-muted">
                场景模板只负责带好筛选条件：课程复习偏向近三年课程，竞赛备赛偏向官方竞赛来源，
                入门科研优先可直接获取全文的文献。
              </p>
            </section>

            <section className="paper-panel mt-6 rounded-2xl p-6 sm:p-8">
              <p className="eyebrow">04 · 版本族与去重</p>
              <h2 className="!mt-3 font-serif text-2xl font-semibold">同一份资料，只出现一次</h2>
              <p>
                一条资料常常同时出现在多个平台。系统对同一类别的资源做三级证据判断：
                标题模糊匹配、内容指纹近重复、语义向量相似。命中证据的资源会进入同一个版本族，
                展示时只出现一个主条目，但保留所有来源链接。
              </p>
              <div className="mt-5 grid gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-line/70 bg-paper/45 p-4">
                  <p className="text-xs font-semibold text-ink">标题相似度</p>
                  <p className="mt-2 font-mono text-2xl text-moss">
                    ≥ {config.title_similarity_threshold}
                  </p>
                  <p className="mt-1 text-[11px] leading-5 text-muted">基于归一化标题的模糊匹配。</p>
                </div>
                <div className="rounded-xl border border-line/70 bg-paper/45 p-4">
                  <p className="text-xs font-semibold text-ink">指纹汉明距离</p>
                  <p className="mt-2 font-mono text-2xl text-moss">
                    ≤ {config.simhash_hamming_threshold}
                  </p>
                  <p className="mt-1 text-[11px] leading-5 text-muted">64 位 SimHash 内容指纹。</p>
                </div>
                <div className="rounded-xl border border-line/70 bg-paper/45 p-4">
                  <p className="text-xs font-semibold text-ink">向量余弦相似度</p>
                  <p className="mt-2 font-mono text-2xl text-moss">
                    ≥ {config.vector_similarity_threshold}
                  </p>
                  <p className="mt-1 text-[11px] leading-5 text-muted">
                    默认哈希向量；可切换本地 bge 小模型。
                  </p>
                </div>
              </div>
              <p className="mt-4 text-xs leading-5 text-muted">
                阈值是工程参数，不是自然定律。合并结果下方始终保留独立来源链接；合并有误时，用户仍能回到原站判断。
              </p>
            </section>

            <section className="mt-6 rounded-2xl border border-rust/25 bg-[#f7ede5]/75 p-6 sm:p-8">
              <div className="flex items-start gap-3">
                <ShieldAlert size={22} className="mt-0.5 shrink-0 text-rust" />
                <div>
                  <p className="eyebrow !text-rust">05 · 边界与局限</p>
                  <h2 className="!mt-2 font-serif text-2xl font-semibold text-ink">我们明确不做什么</h2>
                  <ul className="!mt-3">
                    <li>不判断内容真假，也不替代课程教师、导师或审稿人的专业判断。</li>
                    <li>不抓取需要登录或付费的内容，不转存全文，不绕过站点访问限制。</li>
                    <li>不保证覆盖所有平台；未接入的来源不会出现在结果里。</li>
                    <li>内容摘要来自来源平台，可能缺失、过时或由社区维护，需回到原文核对。</li>
                    <li>
                      中英文查询扩展是一个透明的短语映射表，不是大模型翻译；它只帮助召回，不应被视为语义理解的证明。
                    </li>
                    <li>
                      默认向量是可离线复现的哈希向量；bge-small-zh 需要额外安装与模型缓存，未安装时系统自动回退。
                    </li>
                  </ul>
                </div>
              </div>
            </section>
          </div>

          <aside className="space-y-5 lg:sticky lg:top-24">
            <div className="paper-panel rounded-2xl p-5">
              <p className="eyebrow">当前运行数据</p>
              <dl className="mt-4 space-y-3 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-muted">已收录元数据</dt>
                  <dd className="font-mono text-ink/80">{stats ? formatNumber(stats.resources) : "—"}</dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-muted">版本族</dt>
                  <dd className="font-mono text-ink/80">{stats ? formatNumber(stats.families) : "—"}</dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-muted">已合并重复来源</dt>
                  <dd className="font-mono text-ink/80">
                    {stats ? formatNumber(stats.duplicate_resources_merged) : "—"}
                  </dd>
                </div>
                <div className="flex items-center justify-between gap-2">
                  <dt className="text-muted">平均可信度</dt>
                  <dd className="font-mono text-ink/80">
                    {stats?.average_trust != null ? stats.average_trust.toFixed(2) : "—"}
                  </dd>
                </div>
              </dl>
              <p className="mt-4 border-t border-line/70 pt-3 text-[10px] leading-4 text-muted">
                页面上的数据来自当前后端实例与离线演示快照。
              </p>
            </div>

            <div className="paper-panel rounded-2xl p-5">
              <p className="eyebrow">点击埋点</p>
              {events && events.total_clicks > 0 ? (
                <dl className="mt-4 space-y-3 text-sm">
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">已记录点击</dt>
                    <dd className="font-mono">{events.total_clicks}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">平均点击位次</dt>
                    <dd className="font-mono">
                      {events.average_position != null ? events.average_position.toFixed(1) : "—"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-muted">平均停留</dt>
                    <dd className="font-mono">
                      {events.average_dwell_ms != null
                        ? `${(events.average_dwell_ms / 1000).toFixed(1)}s`
                        : "—"}
                    </dd>
                  </div>
                </dl>
              ) : (
                <p className="mt-3 text-xs leading-6 text-muted">
                  还没有点击数据。用户点“回到原文”时，系统会记录查询、结果位次与停留时间，用于后续内测分析。
                </p>
              )}
              <Link href="/about#limitations" className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-moss hover:text-moss-dark">
                了解埋点用途与隐私边界 <ArrowRight size={12} />
              </Link>
            </div>

            <div className="rounded-2xl border border-line/70 bg-paper/50 p-5 text-xs leading-6 text-muted">
              <p className="flex items-center gap-1.5 font-semibold text-ink/70">
                <Scale size={14} /> 结论可复现、可质疑
              </p>
              <p className="mt-2">
                评分权重、去重阈值、评测脚本与人工标注模板都在仓库里。任何结论都可以被重新计算，
                也可以被数据推翻。
              </p>
            </div>

            <Link href="/" className="btn-primary w-full">
              去检索试试 <ArrowRight size={15} />
            </Link>
          </aside>
        </div>

        <section id="limitations" className="mt-12 rounded-2xl border border-line/70 bg-paper/50 p-6">
          <p className="eyebrow">验证与复现</p>
          <h2 className="mt-2 font-serif text-2xl font-semibold">把评测留在仓库里，而不是只留在演示里</h2>
          <div className="mt-4 grid gap-4 text-sm leading-6 text-ink/65 md:grid-cols-3">
            <div>
              <p className="flex items-center gap-2 font-semibold text-ink/75">
                <CheckCircle2 size={15} className="text-moss" /> 工程验收
              </p>
              <p className="mt-1.5">
                后端关键路径有 pytest 覆盖；采集、打分、去重与接口可以离线运行。
              </p>
            </div>
            <div>
              <p className="flex items-center gap-2 font-semibold text-ink/75">
                <CircleDot size={15} className="text-moss" /> 实验方法
              </p>
              <p className="mt-1.5">
                提供 200 条标注模板、权重校准与对比/消融脚本；实验结论应与人工标注一起报告。
              </p>
            </div>
            <div>
              <p className="flex items-center gap-2 font-semibold text-ink/75">
                <Layers3 size={15} className="text-moss" /> 运行与部署
              </p>
              <p className="mt-1.5">
                本地 SQLite 即可启动；Docker Compose 提供 PostgreSQL、Redis 与前端的一键编排。
              </p>
            </div>
          </div>
        </section>
      </div>
    </>
  );
}
