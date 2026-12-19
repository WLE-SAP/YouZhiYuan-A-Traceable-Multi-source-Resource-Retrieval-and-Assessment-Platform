import type { ResourceKind, SceneInfo } from "@/lib/types";

export const KIND_OPTIONS: { value: ResourceKind | ""; label: string }[] = [
  { value: "", label: "全部" },
  { value: "course", label: "课程" },
  { value: "contest", label: "竞赛" },
  { value: "paper", label: "文献" },
];

export const SOURCE_OPTIONS: { value: string; label: string }[] = [
  { value: "openalex", label: "OpenAlex" },
  { value: "arxiv", label: "arXiv" },
  { value: "crossref", label: "Crossref" },
  { value: "doaj", label: "DOAJ" },
  { value: "github", label: "GitHub" },
  { value: "codeforces", label: "Codeforces" },
  { value: "devpost", label: "Devpost" },
  { value: "mit_ocw", label: "MIT OpenCourseWare" },
  { value: "wikiversity", label: "Wikiversity" },
];

export const SCENE_FALLBACKS: SceneInfo[] = [
  {
    id: "course_review",
    label: "课程复习",
    description: "面向课程复习，优先近三年发布且可直接获取的资料。",
    params: { kind: "course", since_years: 3, sort: "hybrid" },
  },
  {
    id: "contest_prep",
    label: "竞赛备赛",
    description: "面向竞赛备赛，优先竞赛平台与官方来源。",
    params: { kind: "contest", sort: "hybrid" },
  },
  {
    id: "research_intro",
    label: "入门科研",
    description: "面向入门科研，优先可直接获取全文的文献。",
    params: { kind: "paper", has_fulltext: true, sort: "hybrid" },
  },
];

export const SUGGESTED_QUERIES = [
  "信息检索",
  "机器学习",
  "Python",
  "算法竞赛",
  "计算机科学",
  "数据结构",
];

export const SCORE_DIMENSIONS: { key: "authority" | "freshness" | "completeness" | "availability"; label: string; hint: string }[] = [
  { key: "authority", label: "来源权威", hint: "来源平台与发布主体的公开可信度" },
  { key: "freshness", label: "时效", hint: "内容发布或更新的新鲜程度" },
  { key: "completeness", label: "完整度", hint: "摘要、作者、出处等元数据是否齐全" },
  { key: "availability", label: "可得性", hint: "是否可直接访问原文，是否需要登录" },
];

export const KIND_ICONS: Record<string, string> = {
  course: "课程",
  contest: "竞赛",
  paper: "文献",
};

