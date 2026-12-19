export type ResourceKind = "course" | "contest" | "paper";

export interface SourceLink {
  resource_id: number;
  source: string;
  display_name: string;
  title: string;
  url: string;
  published_at: string | null;
  updated_at: string | null;
  has_fulltext: boolean;
  need_login: boolean;
  is_primary: boolean;
}

export interface ScoreBreakdown {
  authority: number;
  freshness: number;
  completeness: number;
  availability: number;
  trust: number;
  relevance: number;
  final: number;
}

export interface SearchItem {
  id: number;
  source: string;
  source_display_name: string;
  title: string;
  url: string;
  kind: ResourceKind | string;
  kind_label: string;
  resource_type: string;
  difficulty: string | null;
  published_at: string | null;
  updated_at: string | null;
  fetched_at: string | null;
  summary: string;
  lang: string | null;
  authors: string[];
  venue: string | null;
  doi: string | null;
  tags: string[];
  need_login: boolean;
  has_fulltext: boolean;
  citation_count: number;
  stars: number;
  family_id: number | null;
  member_count: number;
  sources: SourceLink[];
  score: ScoreBreakdown;
  notes: string[];
  citation: string;
  extra: Record<string, unknown>;
  matched_query?: string | null;
}

export interface Facets {
  kinds: Record<string, number>;
  sources: Record<string, number>;
  access: Record<string, number>;
}

export interface SearchResponse {
  query: string;
  scene: string | null;
  total: number;
  took_ms: number;
  items: SearchItem[];
  facets: Facets;
  page: number;
  page_size: number;
  sort: string;
}

export interface SourceInfo {
  name: string;
  display_name: string;
  kind: ResourceKind;
  category: string;
  homepage: string;
  api_base: string;
  description: string;
  authorization: string;
  robots: string;
  rate_limit: string;
  interval_seconds: number;
  fields: string;
  failure_risk: string;
  failure_plan: string;
  authority: number;
  official: boolean;
  source_priority: number;
  trust_note: string;
  license_note: string;
  query_hint: string;
  resource_count: number;
  family_count: number;
  last_fetched_at: string | null;
  available: boolean;
}

export interface SceneInfo {
  id: string;
  label: string;
  description: string;
  params: Record<string, string | number | boolean>;
}

export interface ConfigInfo {
  app_name: string;
  app_version: string;
  weights: Record<string, number>;
  relevance_weight: number;
  trust_weight: number;
  freshness_bands: number[][];
  embedding_backend: string;
  title_similarity_threshold: number;
  simhash_hamming_threshold: number;
  vector_similarity_threshold: number;
  disclaimer: string;
}

export interface StatsInfo {
  resources: number;
  families: number;
  primary_resources: number;
  duplicate_resources_merged: number;
  kinds: Record<string, number>;
  sources: Record<string, number>;
  last_fetched_at: string | null;
  average_trust: number | null;
  event_count: number;
  average_click_position: number | null;
}

export interface EventStats {
  total_clicks: number;
  average_position: number | null;
  average_dwell_ms: number | null;
  top_queries: { query: string; count: number }[];
  top_sources: { source: string; count: number }[];
  latest_at: string | null;
}

export interface ApiErrorDetail {
  detail?: string | { msg?: string }[];
}
