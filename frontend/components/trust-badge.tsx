import { ShieldCheck } from "lucide-react";

import { scoreToPercent, toneBg, toneText, trustLabel, trustTone } from "@/lib/format";

interface TrustBadgeProps {
  score: number;
  showScore?: boolean;
  className?: string;
}

export function TrustBadge({ score, showScore = true, className = "" }: TrustBadgeProps) {
  const tone = trustTone(score);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold ${toneBg(tone)} ${toneText(tone)} ${className}`}
      title={`可信度 ${scoreToPercent(score)} / 100`}
    >
      <ShieldCheck size={13} />
      {trustLabel(score)}
      {showScore ? <span className="font-mono text-[10px] opacity-70">{score.toFixed(2)}</span> : null}
    </span>
  );
}

