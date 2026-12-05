import type { CostType, Site } from "@/lib/erpnext";
import { man, won } from "@/lib/format";

// 현장 손익 단계 차트(워터폴): 계약 매출에서 원가 항목을 차례로 빼서 이익 또는 손해에 이른다.
// 매출 = 파랑, 원가 = 회색, 결과 = 이익이면 파랑 · 손해면 빨강.

const W = 760, H = 330, L = 64, R = 744, T = 28, B = H - 64;
const TYPES: CostType[] = ["자재비", "외주비", "경비", "인건비"];

type Step = { label: string; from: number; to: number; kind: "rev" | "cost" | "gain" | "loss"; value: number };

export default function Waterfall({ site }: { site: Site }) {
  const steps: Step[] = [{ label: "계약 매출", from: 0, to: site.revenue, kind: "rev", value: site.revenue }];
  let level = site.revenue;
  for (const t of TYPES) {
    const v = site.cost[t] ?? 0;
    if (!v) continue;
    steps.push({ label: t, from: level, to: level - v, kind: "cost", value: -v });
    level -= v;
  }
  const gain = site.profit >= 0;
  steps.push({ label: gain ? "이익" : "손해", from: 0, to: site.profit, kind: gain ? "gain" : "loss", value: site.profit });

  const lo = Math.min(0, ...steps.map((s) => Math.min(s.from, s.to)));
  const hi = Math.max(1, ...steps.map((s) => Math.max(s.from, s.to)));
  const y = (v: number) => T + ((hi - v) / (hi - lo)) * (B - T);
  const slot = (R - L) / steps.length;
  const bw = Math.min(72, slot * 0.56);
  const ticks = niceTicks(lo, hi);

  return (
    <figure className="chart">
      <figcaption><b>매출에서 원가를 빼면</b> <span className="note">부가세 제외 · 간접비 배분 전</span></figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="계약 매출에서 원가를 빼 이익 또는 손해에 이르는 단계 차트" className="wf">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={R} y1={y(t)} y2={y(t)} className={t === 0 ? "zero" : "grid"} />
            <text x={L - 8} y={y(t) + 4} textAnchor="end" className="axis">{man(t)}</text>
          </g>
        ))}
        {steps.map((s, i) => {
          const cx = L + slot * i + slot / 2;
          const top = y(Math.max(s.from, s.to)), bot = y(Math.min(s.from, s.to));
          const next = steps[i + 1];
          const labelY = s.value >= 0 || s.kind === "cost" ? top - 8 : bot + 18;
          return (
            <g key={s.label} className="step">
              <title>{`${s.label} ${won(Math.abs(s.value))}`}</title>
              <rect x={cx - bw / 2} y={top} width={bw} height={Math.max(bot - top, 2)} rx={3} className={s.kind} />
              {next && next.kind === "cost" && (
                <line x1={cx + bw / 2} x2={cx + slot - bw / 2} y1={y(s.to)} y2={y(s.to)} className="link" />
              )}
              <text x={cx} y={s.kind === "cost" ? top - 8 : labelY} textAnchor="middle" className="val">
                {s.kind === "cost" ? `−${man(-s.value)}` : `${s.value < 0 ? "−" : ""}${man(Math.abs(s.value))}`}
              </text>
              <text x={cx} y={H - 12} textAnchor="middle" className={`cat ${s.kind === "gain" || s.kind === "loss" ? "strong" : ""}`}>{s.label}</text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

function niceTicks(lo: number, hi: number) {
  const span = hi - lo || 1;
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-6; v += step) out.push(Math.round(v) || 0);
  if (!out.includes(0)) out.push(0);
  return out;
}
