import Link from "next/link";
import type { Site } from "@/lib/erpnext";
import { man, pct, won } from "@/lib/format";

// 현장별 이익·손해 막대: 가운데 0 기준선에서 이익은 오른쪽(파랑), 손해는 왼쪽(빨강)으로 뻗는다.
// 색만으로 구분하지 않도록 부호(+/−)와 '이익/손해' 글자를 함께 표시한다.
// HTML 막대라 화면 폭에 맞춰 늘고 줄며, 휴대폰에서는 이름·금액 아래 막대가 온다.

export default function ProfitLossChart({ sites }: { sites: Site[] }) {
  const rows = [...sites].sort((a, b) => b.profit - a.profit);
  if (!rows.length) return null;
  const maxPos = Math.max(0, ...rows.map((s) => s.profit));
  const maxNeg = Math.max(0, ...rows.map((s) => -s.profit));
  const span = maxPos + maxNeg || 1;
  const zero = (maxNeg / span) * 100; // 0 기준선 위치(%)

  return (
    <figure className="chart">
      <figcaption>
        <b>현장별 이익·손해</b>
        <span className="legend-inline">
          <span style={{ ["--sw" as string]: "var(--profit)" }}>이익 (+)</span>
          <span style={{ ["--sw" as string]: "var(--loss)" }}>손해 (−)</span>
        </span>
      </figcaption>
      <ol className="plbars" role="list" aria-label="현장별 이익과 손해">
        {rows.map((s) => {
          const gain = s.profit >= 0;
          const w = Math.max((Math.abs(s.profit) / span) * 100, 0.6);
          return (
            <li key={s.name} title={`계약 매출 ${won(s.revenue)} · 원가 ${won(s.total_cost)} · ${gain ? "이익" : "손해"} ${won(Math.abs(s.profit))}`}>
              <Link className="nm" href={`/sites/${encodeURIComponent(s.name)}`}>{s.project_name}</Link>
              <span className={`amt ${gain ? "gain-text" : "loss-text"}`}>
                {gain ? "+" : "−"}{man(Math.abs(s.profit))} {gain ? "이익" : "손해"}
                {s.margin != null && <small> {pct(s.margin)}</small>}
              </span>
              <span className="track" style={{ ["--zero" as string]: `${zero}%` }}>
                <i className={gain ? "gain" : "loss"}
                  style={gain ? { left: `${zero}%`, width: `${w}%` } : { left: `${zero - w}%`, width: `${w}%` }} />
              </span>
            </li>
          );
        })}
      </ol>
      <div className="plaxis" style={{ ["--zero" as string]: `${(maxNeg / span) * 100}%` }}><span>0</span></div>
    </figure>
  );
}
