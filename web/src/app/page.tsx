import { getSites } from "@/lib/erpnext";

export const dynamic = "force-dynamic";

const won = (n: number) => `${Math.round(n ?? 0).toLocaleString("ko-KR")}원`;

// 현장별 손익 (설계 초안 1순위)
export default async function Home() {
  const sites = await getSites();
  return (
    <main style={{ maxWidth: 960, margin: "0 auto", padding: 16 }}>
      <h1>현장별 손익</h1>
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th align="left">현장</th>
            <th align="left">고객</th>
            <th align="right">청구 매출</th>
            <th align="right">원가(매입)</th>
            <th align="right">이익</th>
            <th align="right">이익률</th>
          </tr>
        </thead>
        <tbody>
          {sites.map((s) => {
            const over = s.estimated_costing > 0 && s.total_purchase_cost > s.estimated_costing;
            return (
              <tr key={s.name} style={{ borderTop: "1px solid #ddd", color: over ? "#c00" : undefined }}>
                <td>{s.project_name}</td>
                <td>{s.customer ?? "-"}</td>
                <td align="right">{won(s.total_billed_amount)}</td>
                <td align="right">{won(s.total_purchase_cost)}</td>
                <td align="right">{won(s.gross_margin)}</td>
                <td align="right">{(s.per_gross_margin ?? 0).toFixed(1)}%</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p style={{ color: "#666" }}>빨간 줄은 실제 원가가 예상 원가를 넘은 현장입니다.</p>
    </main>
  );
}
