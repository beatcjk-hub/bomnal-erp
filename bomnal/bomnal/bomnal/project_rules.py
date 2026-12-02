"""현장(Project) 중심 규칙.

1. 매입·매출 문서는 현장(Project) 없이 제출할 수 없다.
2. 매출 청구가 제출·취소되면 해당 현장의 손익을 바로 다시 계산한다.
"""

import frappe
from frappe import _

# 현장 지정이 필수인 문서
PROJECT_REQUIRED = ("Purchase Order", "Purchase Invoice", "Sales Order", "Sales Invoice")


def _projects(doc):
	"""문서 머리와 품목 줄에 지정된 현장 목록."""
	names = {doc.get("project")}
	names.update(row.get("project") for row in doc.get("items") or [])
	return {n for n in names if n}


def require_project(doc, method=None):
	"""제출 전에 현장이 지정됐는지 확인한다."""
	if doc.doctype not in PROJECT_REQUIRED:
		return
	if doc.get("is_opening") == "Yes":  # 천연경영 이월 잔액은 현장 없음
		return
	if doc.get("project"):
		return
	missing = [row.idx for row in doc.get("items") or [] if not row.get("project")]
	if missing:
		frappe.throw(
			_("현장(Project)을 지정해야 합니다. 문서 머리 또는 품목 {0}행에 현장을 입력하세요.").format(
				", ".join(map(str, missing))
			),
			title=_("현장 미지정"),
		)


def refresh_project_margin(doc, method=None):
	"""현장 손익(청구액, 원가, 이익률)을 다시 계산한다."""
	for name in _projects(doc):
		project = frappe.get_doc("Project", name)
		project.update_billed_amount()
		project.update_purchase_costing()
		project.calculate_gross_margin()
		project.db_update()


def fill_item_project(doc, method=None):
	"""문서 머리의 현장을 품목 줄에도 채운다.

	ERPNext는 매입원가를 품목 줄의 현장 기준으로 집계하므로, 머리에만 현장이 있으면
	현장 원가에 잡히지 않는다.
	"""
	if not doc.get("project"):
		return
	for row in doc.get("items") or []:
		if hasattr(row, "project") and not row.get("project"):
			row.project = doc.project
