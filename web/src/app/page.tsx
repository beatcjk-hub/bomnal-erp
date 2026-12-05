import Link from "next/link";
import { getSites } from "@/lib/erpnext";
import ProfitLossChart from "@/components/ProfitLossChart";
import { man, pct, won } from "@/lib/format";

export const dynamic = "force-dynamic";

// 현장별 손익 대시보드 (설계 초안 1순위)
export default async function Home() {
  const sites = await getSites();
  const active = sites.filter((s) => s.status !== "Cancelled");
  const sum = (k: "revenue" | "total_cost" | "profit" | "unbilled") =>
    active.reduce((a, s) => a + (s[k] ?? 0), 0);
  const revenue = sum("revenue");
  const profit = sum("profit");
  const over = active.filter((s) => s.over_budget);
  const losing = active.filter((s) => s.profit < 0);
  const gaining = active.length - losing.length;

  return (
    <>
      <h1>현장별 손익</h1>
      <p className="sub">현장 {active.length}곳 · 부가세 제외 금액 · 간접비 배분 전</p>

      <section className="tiles">
        <div className="tile"><div className="k">계약 매출</div><div className="v">{man(revenue)}</div></div>
        <div className="tile"><div className="k">현장 원가</div><div className="v">{man(sum("total_cost"))}</div></div>
        <div className={`tile ${profit < 0 ? "loss" : "gain"}`}><div className="k">전체 {profit < 0 ? "손해" : "이익"} (이익률)</div>
          <div className={`v ${profit < 0 ? "loss-text" : "gain-text"}`}>{profit < 0 ? "−" : "+"}{man(Math.abs(profit))} <small>{pct(revenue ? (profit / revenue) * 100 : null)}</small></div></div>
        <div className="tile"><div className="k">이익 현장 / 손해 현장</div>
          <div className="v"><span className="gain-text">{gaining}곳</span> / <span className={losing.length ? "loss-text" : ""}>{losing.length}곳</span></div></div>
        <div className="tile"><div className="k">예상 원가 초과</div><div className={`v ${over.length ? "warn-text" : ""}`}>{over.length}곳</div></div>
      </section>

      <ProfitLossChart sites={active} />

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>현장</th>
              <th className="hide-sm">고객</th>
              <th className="n hide-sm">계약 매출</th>
              <th className="n hide-sm">원가</th>
              <th className="n">손익</th>
              <th className="n hide-sm">이익률</th>
              <th className="hide-sm">예상 원가 대비</th>
            </tr>
          </thead>
          <tbody>
            {[...active].sort((a, b) => a.profit - b.profit).map((s) => {
              const used = Math.min(s.cost_vs_estimate ?? 0, 100);
              return (
                <tr key={s.name} className={s.over_budget ? "over" : ""}>
                  <td>
                    <Link href={`/sites/${encodeURIComponent(s.name)}`}>{s.project_name}</Link>
                    {s.over_budget && <span className="badge hide-sm">원가 초과</span>}
                  </td>
                  <td className="hide-sm">{s.customer ?? "-"}</td>
                  <td className="n hide-sm">{won(s.revenue)}</td>
                  <td className="n hide-sm">{won(s.total_cost)}</td>
                  <td className={`n ${s.profit < 0 ? "loss-text" : "gain-text"}`}>
                    <span className={`pill ${s.profit < 0 ? "loss" : "gain"}`}>{s.profit < 0 ? "손해" : "이익"}</span>{" "}
                    {s.profit < 0 ? "−" : "+"}{won(Math.abs(s.profit))}
                  </td>
                  <td className="n hide-sm">{pct(s.margin)}</td>
                  <td className="hide-sm">
                    {s.cost_vs_estimate == null ? <span className="note">예상 원가 없음</span> : (
                      <><span className={`meter ${s.over_budget ? "over" : ""}`}><i style={{ width: `${used}%` }} /></span>{pct(s.cost_vs_estimate)}</>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p className="note">계약 매출 = 본계약 + 추가공사 − 감액. 수주가 없는 현장은 청구액 기준입니다. 목록은 손해가 큰 현장부터 보여 줍니다.</p>
    </>
  );
}
