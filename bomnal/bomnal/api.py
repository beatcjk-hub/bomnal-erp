"""현장 손익 API (Next.js 화면에서 호출).

현장 이익 = (본계약 + 추가공사 − 감액) − (자재비 + 외주비 + 경비 + 인건비)
- 계약: 제출된 수주(Sales Order), 계약 구분별
- 원가: 제출된 매입(Purchase Invoice) 품목 줄의 현장 기준, 원가 구분별 (부가세 제외)
- 경비: HRMS가 설치돼 있으면 승인된 경비 청구(Expense Claim)도 포함
- 인건비: 타임시트 원가(Timesheet costing)
- 수주가 없는 현장은 청구액을 매출로 본다
간접비 배분은 아직 포함하지 않는다(월말 배분 기능 예정).
"""

import frappe
from frappe.utils import flt

COST_TYPES = ("자재비", "외주비", "경비", "인건비")


def _by_project(sql, params=None):
	out = {}
	for row in frappe.db.sql(sql, params or {}, as_dict=True):
		out.setdefault(row.project, {})[row.get("kind") or ""] = flt(row.amount)
	return out


@frappe.whitelist()
def site_pnl(project: str | None = None):
	"""현장별 손익 목록. project를 주면 그 현장만 (상세 매입 내역 포함)."""
	cond = "AND p.name = %(project)s" if project else ""
	params = {"project": project}
	projects = frappe.db.sql(f"""
		SELECT p.name, p.project_name, p.customer, p.status, p.estimated_costing,
		       p.expected_start_date, p.expected_end_date
		FROM `tabProject` p WHERE 1=1 {cond} ORDER BY p.creation DESC""", params, as_dict=True)
	if not projects:
		return []

	pcond = "AND project = %(project)s" if project else "AND IFNULL(project, '') != ''"
	contracts = _by_project(f"""
		SELECT project, IFNULL(order_kind, '본계약') kind, SUM(base_net_total) amount
		FROM `tabSales Order` WHERE docstatus = 1 {pcond} GROUP BY project, kind""", params)
	billing = _by_project(f"""
		SELECT project, 'billed' kind, SUM(base_net_total) amount
		FROM `tabSales Invoice` WHERE docstatus = 1 AND is_opening = 'No' {pcond} GROUP BY project
		UNION ALL
		SELECT project, 'received' kind, SUM(base_grand_total - outstanding_amount) amount
		FROM `tabSales Invoice` WHERE docstatus = 1 AND is_opening = 'No' {pcond} GROUP BY project""", params)
	icond = "AND i.project = %(project)s" if project else "AND IFNULL(i.project, '') != ''"
	costs = _by_project(f"""
		SELECT i.project, IFNULL(pi.cost_type, '자재비') kind, SUM(i.base_net_amount) amount
		FROM `tabPurchase Invoice Item` i JOIN `tabPurchase Invoice` pi ON pi.name = i.parent
		WHERE pi.docstatus = 1 AND pi.is_opening = 'No' {icond} GROUP BY i.project, kind""", params)
	labor = _by_project(f"""
		SELECT i.project, '인건비' kind, SUM(i.costing_amount) amount
		FROM `tabTimesheet Detail` i JOIN `tabTimesheet` t ON t.name = i.parent
		WHERE t.docstatus = 1 {icond} GROUP BY i.project""", params)
	claims = {}
	if frappe.db.table_exists("Expense Claim"):
		claims = _by_project(f"""
			SELECT project, '경비' kind, SUM(total_sanctioned_amount) amount
			FROM `tabExpense Claim` WHERE docstatus = 1 {pcond} GROUP BY project""", params)

	result = []
	for p in projects:
		c = contracts.get(p.name, {})
		b = billing.get(p.name, {})
		cost = {t: 0.0 for t in COST_TYPES}
		for src in (costs, labor, claims):
			for k, v in src.get(p.name, {}).items():
				cost[k] = cost.get(k, 0.0) + v
		contract = c.get("본계약", 0) + c.get("추가공사", 0) - c.get("감액", 0)
		billed = b.get("billed", 0)
		revenue = contract or billed
		total_cost = sum(cost.values())
		profit = revenue - total_cost
		est = flt(p.estimated_costing)
		row = {
			**p,
			"contract": c.get("본계약", 0), "change_order": c.get("추가공사", 0), "reduction": c.get("감액", 0),
			"revenue": revenue, "billed": billed, "received": b.get("received", 0),
			"unbilled": max(revenue - billed, 0),
			"cost": cost, "total_cost": total_cost, "profit": profit,
			"margin": round(profit / revenue * 100, 1) if revenue else None,
			"cost_vs_estimate": round(total_cost / est * 100, 1) if est else None,
			"over_budget": bool(est and total_cost > est),
		}
		if project:
			row["purchases"] = frappe.db.sql("""
				SELECT pi.name, pi.posting_date, pi.supplier_name, IFNULL(pi.cost_type, '자재비') cost_type,
				       pi.fund_source, SUM(i.base_net_amount) amount
				FROM `tabPurchase Invoice Item` i JOIN `tabPurchase Invoice` pi ON pi.name = i.parent
				WHERE pi.docstatus = 1 AND i.project = %(project)s
				GROUP BY pi.name ORDER BY pi.posting_date DESC, pi.name DESC""", params, as_dict=True)
		result.append(row)
	return result
