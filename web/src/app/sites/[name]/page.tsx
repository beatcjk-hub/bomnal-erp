import Link from "next/link";
import { notFound } from "next/navigation";
import Waterfall from "@/components/Waterfall";
import { getSite, type CostType } from "@/lib/erpnext";
import { pct, won } from "@/lib/format";

export const dynamic = "force-dynamic";

// 현장 상세: 계약·청구·원가 구성·매입 내역
export default async function SitePage({ params }: { params: Promise<{ name: string }> }) {
  const { name } = await params;
  const s = await getSite(decodeURIComponent(name));
  if (!s) notFound();

  const types: CostType[] = ["자재비", "외주비", "경비", "인건비"];

  return (
    <>
      <p className="sub"><Link href="/">← 현장 목록</Link></p>
      <h1>{s.project_name}{s.over_budget && <span className="badge">원가 초과</span>}</h1>
      <p className="sub">{s.customer ?? "고객 미지정"} · {s.name}</p>

      <section className="tiles">
        <div className="tile"><div className="k">계약 매출</div><div className="v">{won(s.revenue)}</div></div>
        <div className="tile"><div className="k">현장 원가</div><div className="v">{won(s.total_cost)}</div></div>
        <div className={`tile ${s.profit < 0 ? "loss" : "gain"}`}><div className="k">{s.profit < 0 ? "손해" : "이익"} · 이익률</div>
          <div className={`v ${s.profit < 0 ? "loss-text" : "gain-text"}`}>{s.profit < 0 ? "−" : "+"}{won(Math.abs(s.profit))} <small>{pct(s.margin)}</small></div></div>
      </section>

      <Waterfall site={s} />

      <div className="card">
        <h2>매출</h2>
        <table>
          <tbody>
            <tr><td>본계약</td><td className="n">{won(s.contract)}</td></tr>
            <tr><td>추가공사</td><td className="n">{won(s.change_order)}</td></tr>
            <tr><td>감액</td><td className="n">{s.reduction ? `−${won(s.reduction)}` : won(0)}</td></tr>
            <tr><td><b>계약 매출</b></td><td className="n"><b>{won(s.revenue)}</b></td></tr>
            <tr><td>청구</td><td className="n">{won(s.billed)}</td></tr>
            <tr><td>입금</td><td className="n">{won(s.received)}</td></tr>
            <tr><td>미청구</td><td className="n">{won(s.unbilled)}</td></tr>
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2>원가 구성{s.estimated_costing ? ` · 예상 원가 ${won(s.estimated_costing)} 대비 ${pct(s.cost_vs_estimate)}` : ""}</h2>
        <table>
          <thead><tr><th>항목</th><th className="n">금액</th><th className="n">매출 대비</th></tr></thead>
          <tbody>
            {types.map((t) => (
              <tr key={t}><td>{t}</td><td className="n">{won(s.cost[t])}</td>
                <td className="n">{s.revenue ? pct((s.cost[t] / s.revenue) * 100) : "-"}</td></tr>
            ))}
            <tr><td><b>합계</b></td><td className="n"><b>{won(s.total_cost)}</b></td>
              <td className={`n ${s.over_budget ? "loss-text" : ""}`}>{s.revenue ? pct((s.total_cost / s.revenue) * 100) : "-"}</td></tr>
          </tbody>
        </table>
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
