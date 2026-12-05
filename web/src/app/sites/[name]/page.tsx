import Link from "next/link";
import { notFound } from "next/navigation";
import { getSite, type CostType } from "@/lib/erpnext";
import { COST_COLORS, pct, won } from "@/lib/format";

export const dynamic = "force-dynamic";

// 현장 상세: 계약·청구·원가 구성·매입 내역
export default async function SitePage({ params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  const s = await getSite(decodeURIComponent(name));
  if (!s) notFound();

  const types = Object.keys(COST_COLORS) as CostType[];
  const costBase = Math.max(s.total_cost, s.estimated_costing || 0, 1);

  return (
    <>
      <p className="sub"><Link href="/">← 현장 목록</Link></p>
      <h1>{s.project_name}{s.over_budget && <span className="badge">원가 초과</span>}</h1>
      <p className="sub">{s.customer ?? "고객 미지정"} · {s.name}</p>

      <section className="tiles">
        <div className="tile"><div className="k">계약 매출</div><div className="v">{won(s.revenue)}</div></div>
        <div className="tile"><div className="k">현장 원가</div><div className="v">{won(s.total_cost)}</div></div>
        <div className="tile"><div className="k">이익 · 이익률</div>
          <div className={`v ${s.profit < 0 ? "neg" : ""}`}>{won(s.profit)} <small>{pct(s.margin)}</small></div></div>
      </section>

      <div className="card">
        <h2>매출</h2>
        <table>
          <tbody>
            <tr><td>본계약</td><td className="n">{won(s.contract)}</td></tr>
            <tr><td>추가공사</td><td className="n">{won(s.change_order)}</td></tr>
            <tr><td>감액</td><td className="n">−{won(s.reduction)}</td></tr>
            <tr><td><b>계약 매출</b></td><td className="n"><b>{won(s.revenue)}</b></td></tr>
            <tr><td>청구</td><td className="n">{won(s.billed)}</td></tr>
            <tr><td>입금</td><td className="n">{won(s.received)}</td></tr>
            <tr><td>미청구</td><td className="n">{won(s.unbilled)}</td></tr>
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2>원가 구성 {s.estimated_costing ? `· 예상 원가 ${won(s.estimated_costing)}의 ${pct(s.cost_vs_estimate)}` : ""}</h2>
        <div className="stack" title="막대 전체 길이 = 예상 원가와 실제 원가 중 큰 값">
          {types.map((t) => s.cost[t] > 0 && (
            <i key={t} style={{ width: `${(s.cost[t] / costBase) * 100}%`, background: COST_COLORS[t] }} />
          ))}
        </div>
        <div className="legend">
          {types.map((t) => (
            <span key={t} style={{ ["--sw" as string]: COST_COLORS[t] }}>{t} {won(s.cost[t])}</span>
          ))}
        </div>
      </div>

      <div className="card">
        <h2>매입 내역</h2>
        <table>
          <thead>
            <tr><th>일자</th><th>거래처</th><th>원가 구분</th><th className="hide-sm">자금 출처</th><th className="n">공급가액</th></tr>
          </thead>
          <tbody>
            {(s.purchases ?? []).map((p) => (
              <tr key={p.name}>
                <td>{p.posting_date}</td><td>{p.supplier_name}</td><td>{p.cost_type}</td>
                <td className="hide-sm">{p.fund_source ?? "-"}</td><td className="n">{won(p.amount)}</td>
              </tr>
            ))}
            {!s.purchases?.length && <tr><td colSpan={5} className="note">매입 내역이 없습니다.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}
