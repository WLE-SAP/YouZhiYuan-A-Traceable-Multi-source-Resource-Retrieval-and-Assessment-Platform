"use client";

import { useEffect, useState } from "react";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
} from "recharts";

import type { ScoreBreakdown } from "@/lib/types";

const DIMENSIONS = [
  { key: "authority", name: "来源权威" },
  { key: "freshness", name: "时效" },
  { key: "completeness", name: "完整度" },
  { key: "availability", name: "可得性" },
] as const;

export function ScoreRadar({ score }: { score: ScoreBreakdown }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  const data = DIMENSIONS.map((dimension) => ({
    name: dimension.name,
    value: Math.round((score[dimension.key] || 0) * 100),
  }));

  if (!mounted) {
    return <div className="h-[280px] w-full animate-pulse rounded-2xl bg-paper-deep/50" />;
  }

  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#d7cfbf" />
          <PolarAngleAxis
            dataKey="name"
            tick={{ fill: "#51605a", fontSize: 12, fontFamily: "sans-serif" }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 100]}
            tick={false}
            axisLine={false}
          />
          <Radar
            name="可信度维度"
            dataKey="value"
            stroke="#1f6b58"
            strokeWidth={2}
            fill="#1f6b58"
            fillOpacity={0.2}
            dot={{ r: 2.5, fill: "#1f6b58", stroke: "#fbf8f1", strokeWidth: 1.5 }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

