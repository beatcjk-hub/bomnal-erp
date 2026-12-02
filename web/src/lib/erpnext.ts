// ERPNext REST API 클라이언트 (서버에서만 사용)
// 환경변수: ERPNEXT_URL, ERPNEXT_API_KEY, ERPNEXT_API_SECRET

const base = process.env.ERPNEXT_URL ?? "http://localhost:8080";
const auth = `token ${process.env.ERPNEXT_API_KEY}:${process.env.ERPNEXT_API_SECRET}`;

export async function getList<T>(
  doctype: string,
  fields: string[],
  filters: unknown[] = [],
  orderBy = "modified desc",
): Promise<T[]> {
  const q = new URLSearchParams({
    fields: JSON.stringify(fields),
    filters: JSON.stringify(filters),
    order_by: orderBy,
    limit_page_length: "500",
  });
  const res = await fetch(`${base}/api/resource/${encodeURIComponent(doctype)}?${q}`, {
    headers: { Authorization: auth },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`ERPNext ${doctype} 조회 실패: ${res.status}`);
  return (await res.json()).data as T[];
}

export type Site = {
  name: string;
  project_name: string;
  customer: string | null;
  status: string;
  estimated_costing: number;
  total_billed_amount: number;
  total_purchase_cost: number;
  gross_margin: number;
  per_gross_margin: number;
};

// 현장(Project) 목록과 손익
// TODO: HRMS 앱 설치 후 경비 청구(total_expense_claim)도 원가에 포함
export function getSites() {
  return getList<Site>("Project", [
    "name", "project_name", "customer", "status", "estimated_costing",
    "total_billed_amount", "total_purchase_cost",
    "gross_margin", "per_gross_margin",
  ]);
}
