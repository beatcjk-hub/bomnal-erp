// ERPNext REST API 클라이언트 (서버에서만 사용)
// 환경변수: ERPNEXT_URL, ERPNEXT_API_KEY, ERPNEXT_API_SECRET

const base = process.env.ERPNEXT_URL ?? "http://localhost:8080";
const auth = `token ${process.env.ERPNEXT_API_KEY}:${process.env.ERPNEXT_API_SECRET}`;

async function call<T>(method: string, params: Record<string, string> = {}): Promise<T> {
  const q = new URLSearchParams(params);
  const res = await fetch(`${base}/api/method/${method}?${q}`, {
    headers: { Authorization: auth },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`ERPNext ${method} 호출 실패: ${res.status}`);
  return (await res.json()).message as T;
}

export type CostType = "자재비" | "외주비" | "경비" | "인건비";

export type Purchase = {
  name: string;
  posting_date: string;
  supplier_name: string;
  cost_type: CostType;
  fund_source: string | null;
  amount: number;
};

/** 현장 손익 (커스텀 앱 bomnal.api.site_pnl 결과) */
export type Site = {
  name: string;
  project_name: string;
  customer: string | null;
  status: string;
  estimated_costing: number;
  expected_start_date: string | null;
  expected_end_date: string | null;
  contract: number;
  change_order: number;
  reduction: number;
  revenue: number;
  billed: number;
  received: number;
  unbilled: number;
  cost: Record<CostType, number>;
  total_cost: number;
  profit: number;
  margin: number | null;
  cost_vs_estimate: number | null;
  over_budget: boolean;
  purchases?: Purchase[];
};

export const getSites = () => call<Site[]>("bomnal.api.site_pnl");

export async function getSite(name: string) {
  const rows = await call<Site[]>("bomnal.api.site_pnl", { project: name });
  return rows[0] ?? null;
}
