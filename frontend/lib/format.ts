import type { SourceLink } from "@/lib/types";

export function formatDate(value: string | null | undefined, style: "short" | "long" = "short"): string {
  if (!value) return "日期未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "日期未知";
  if (style === "long") {
    return new Intl.DateTimeFormat("zh-CN", {
      year: "numeric",
      month: "long",
      day: "numeric",
    }).format(date);
  }
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "short",
  }).format(date);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知";
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  if (value >= 10000) return `${(value / 10000).toFixed(1)} 万`;
  return new Intl.NumberFormat("zh-CN").format(value);
}

export function scoreToPercent(value: number): number {
  return Math.round(Math.max(0, Math.min(1, value || 0)) * 100);
}

export function trustTone(value: number): "high" | "medium" | "low" {
  if (value >= 0.78) return "high";
  if (value >= 0.62) return "medium";
  return "low";
}

export function trustLabel(value: number): string {
  const tone = trustTone(value);
  if (tone === "high") return "可信度较高";
  if (tone === "medium") return "可信度中等";
  return "建议核实";
}

export function toneText(tone: "high" | "medium" | "low"): string {
  if (tone === "high") return "text-moss-dark";
  if (tone === "medium") return "text-amber";
  return "text-muted";
}

export function toneBg(tone: "high" | "medium" | "low"): string {
  if (tone === "high") return "bg-mosslight";
  if (tone === "medium") return "bg-amber-50";
  return "bg-stone-100";
}

export function truncate(value: string, length = 120): string {
  if (!value) return "";
  return value.length > length ? `${value.slice(0, length).trim()}…` : value;
}

export function sourceNames(sources: SourceLink[]): string {
  return Array.from(new Set(sources.map((source) => source.display_name))).join(" · ");
}

export function scoreColor(value: number): string {
  const tone = trustTone(value);
  if (tone === "high") return "bg-moss";
  if (tone === "medium") return "bg-amber";
  return "bg-stone-400";
}

export function dateStamp(): string {
  return new Intl.DateTimeFormat("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  })
    .format(new Date())
    .replaceAll("/", "-");
}

