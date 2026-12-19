import { SCORE_DIMENSIONS } from "@/lib/constants";
import type { ScoreBreakdown } from "@/lib/types";
import { scoreColor, scoreToPercent } from "@/lib/format";

interface ScoreBarsProps {
  score: Pick<ScoreBreakdown, "authority" | "freshness" | "completeness" | "availability">;
  compact?: boolean;
}

export function ScoreBars({ score, compact = false }: ScoreBarsProps) {
  return (
    <div className={compact ? "space-y-2.5" : "space-y-4"}>
      {SCORE_DIMENSIONS.map((dimension) => {
        const value = score[dimension.key] || 0;
        const percent = scoreToPercent(value);
        return (
          <div key={dimension.key} title={dimension.hint}>
            <div className="mb-1 flex items-center justify-between gap-2 text-xs">
              <span className="text-ink/65">{dimension.label}</span>
              <span className="font-mono text-[11px] font-medium text-ink/55">{percent}</span>
            </div>
            <div
              className="metric-bar"
              role="progressbar"
              aria-label={dimension.label}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={percent}
            >
              <div
                className={`metric-fill ${scoreColor(value)}`}
                style={{ width: `${percent}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

