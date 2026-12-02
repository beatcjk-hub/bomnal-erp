"""세금 템플릿 자동 적용.

화면에서는 템플릿을 고르면 세금 줄이 채워지지만, API(Next.js 화면, 이관 스크립트)로
만들면 비어 있다. 템플릿만 지정됐고 세금 줄이 없으면 템플릿에서 채운다.
"""

from erpnext.controllers.accounts_controller import get_taxes_and_charges


def fill_taxes(doc, method=None):
	if doc.get("taxes") or not doc.get("taxes_and_charges"):
		return
	master = "Sales Taxes and Charges Template" if doc.doctype.startswith("Sales") or doc.doctype == "Quotation" \
		else "Purchase Taxes and Charges Template"
	for row in get_taxes_and_charges(master, doc.taxes_and_charges) or []:
		doc.append("taxes", row)
