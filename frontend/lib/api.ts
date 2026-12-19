import type {
  ConfigInfo,
  EventStats,
  SceneInfo,
  SearchItem,
  SearchResponse,
  SourceInfo,
  StatsInfo,
} from "@/lib/types";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "/api").replace(/\/$/, "");

type QueryValue = string | number | boolean | null | undefined;

function toQueryString(params?: Record<string, QueryValue>): string {
  if (!params) return "";
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === "") continue;
    search.set(key, String(value));
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

async function apiGet<T>(path: string, params?: Record<string, QueryValue>): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}${toQueryString(params)}`, {
      cache: "no-store",
    });
  } catch {
    throw new Error("无法连接后端服务，请确认 FastAPI 已启动（默认 http://127.0.0.1:8000）。");
  }
  if (!response.ok) {
    let detail = `请求失败（${response.status}）`;
    try {
      const payload = (await response.json()) as { detail?: string | { msg?: string }[] };
      if (typeof payload.detail === "string") detail = payload.detail;
      else if (Array.isArray(payload.detail)) {
        detail = payload.detail.map((entry) => entry.msg || "").filter(Boolean).join("；") || detail;
      }
    } catch {
      // Keep the status-based fallback message.
    }
    throw new Error(detail);
  }
  return (await response.json()) as T;
}

export interface SearchQuery {
  q?: string;
  kind?: string;
  source?: string;
  need_login?: boolean;
  has_fulltext?: boolean;
  since_years?: number;
  resource_type?: string;
  sort?: string;
  limit?: number;
  offset?: number;
  scene?: string;
}

export function searchResources(params: SearchQuery): Promise<SearchResponse> {
  return apiGet<SearchResponse>("/search", { ...params });
}

export function getItem(id: number | string): Promise<SearchItem> {
  return apiGet<SearchItem>(`/items/${id}`);
}

export function getSources(): Promise<SourceInfo[]> {
  return apiGet<SourceInfo[]>("/sources");
}

export function getScenes(): Promise<SceneInfo[]> {
  return apiGet<SceneInfo[]>("/scenes");
}

export function getConfig(): Promise<ConfigInfo> {
  return apiGet<ConfigInfo>("/config");
}

export function getStats(): Promise<StatsInfo> {
  return apiGet<StatsInfo>("/stats");
}

export function getEventStats(): Promise<EventStats> {
  return apiGet<EventStats>("/events/stats");
}

export interface ClickPayload {
  query: string;
  result_id: number;
  clicked_url: string;
  position: number;
  dwell_ms?: number;
  session_id?: string;
}

export async function trackClick(payload: ClickPayload): Promise<void> {
  try {
    await fetch(`${API_BASE}/events`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      keepalive: true,
    });
  } catch {
    // Analytics must never block opening the original resource.
  }
}

