"""한국 기본 설정: 사업자 정보 필드, 자금 출처, 부가세 10% 템플릿.

설치할 때 한 번 실행되고, 회사를 새로 만들 때도 실행된다.
여러 번 실행해도 결과는 같다.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

FUND_SOURCES = "\n법인카드\n법인계좌\n현금 전도금\n직원 개인 선지출"

_BIZ_FIELDS = [
	{"fieldname": "bomnal_biz_section", "fieldtype": "Section Break", "label": "사업자 정보", "insert_after": "tax_id"},
	{"fieldname": "biz_reg_no", "fieldtype": "Data", "label": "사업자등록번호", "insert_after": "bomnal_biz_section",
	 "description": "숫자 10자리 (하이픈 없이 입력해도 됨)", "in_standard_filter": 1, "unique": 0},
	{"fieldname": "ceo_name", "fieldtype": "Data", "label": "대표자", "insert_after": "biz_reg_no"},
	{"fieldname": "bomnal_biz_col", "fieldtype": "Column Break", "insert_after": "ceo_name"},
	{"fieldname": "biz_type", "fieldtype": "Data", "label": "업태", "insert_after": "bomnal_biz_col"},
	{"fieldname": "biz_item", "fieldtype": "Data", "label": "종목", "insert_after": "biz_type"},
]

_FUND_FIELD = {"fieldname": "fund_source", "fieldtype": "Select", "label": "자금 출처",
	"options": FUND_SOURCES, "in_list_view": 1, "in_standard_filter": 1}

# 천연경영 원본 코드 (이관 대조용)
def _legacy(insert_after):
	return {"fieldname": "legacy_code", "fieldtype": "Data", "label": "천연경영 코드",
		"read_only": 1, "search_index": 1, "insert_after": insert_after}


CUSTOM_FIELDS = {
	"Customer": [*_BIZ_FIELDS, _legacy("disabled")],
	"Supplier": [*_BIZ_FIELDS, _legacy("disabled")],
	"Item": [_legacy("item_group")],
	"Company": _BIZ_FIELDS,
	"Quotation": [{"fieldname": "project", "fieldtype": "Link", "options": "Project", "label": "현장",
		"insert_after": "party_name", "in_standard_filter": 1,
		"description": "수주로 바꾸면 같은 현장이 수주에 그대로 넘어갑니다"}],
	"Sales Order": [{"fieldname": "order_kind", "fieldtype": "Select", "label": "계약 구분",
		"options": "본계약\n추가공사\n감액", "default": "본계약", "insert_after": "project",
		"in_list_view": 1, "in_standard_filter": 1,
		"description": "감액은 금액을 양수로 입력하면 현장 매출에서 뺍니다"}],
	"Purchase Invoice": [
		{**_FUND_FIELD, "insert_after": "project"},
		{"fieldname": "cost_type", "fieldtype": "Select", "label": "원가 구분",
			"options": "자재비\n외주비\n경비", "default": "자재비", "insert_after": "fund_source",
			"in_list_view": 1, "in_standard_filter": 1},
	],
	"Payment Entry": [{**_FUND_FIELD, "insert_after": "mode_of_payment"}],
	"Journal Entry": [{**_FUND_FIELD, "insert_after": "voucher_type"}],
}


def after_install():
	create_custom_fields(CUSTOM_FIELDS, update=True)
	for company in frappe.get_all("Company", pluck="name"):
		setup_company(company)
	frappe.db.commit()


def on_company_insert(doc, method=None):
	setup_company(doc.name)


def _account(company, account_name, parent_name, account_type):
	abbr = frappe.get_cached_value("Company", company, "abbr")
	name = f"{account_name} - {abbr}"
	if frappe.db.exists("Account", name):
		return name
	parent = frappe.db.get_value("Account", {"company": company, "account_name": parent_name, "is_group": 1})
	if not parent:
		return None
	acc = frappe.get_doc({"doctype": "Account", "company": company, "account_name": account_name,
		"parent_account": parent, "account_type": account_type, "is_group": 0})
	acc.insert(ignore_permissions=True)
	return acc.name


def setup_company(company):
	"""부가세 계정과 10% 세금 템플릿을 만든다."""
	abbr = frappe.get_cached_value("Company", company, "abbr")
	vat_out = _account(company, "부가세예수금", "Duties and Taxes", "Tax")
	vat_in = _account(company, "부가세대급금", "Current Assets", "Tax")
	for doctype, account in (
		("Sales Taxes and Charges Template", vat_out),
		("Purchase Taxes and Charges Template", vat_in),
	):
		title = "부가세 10%"
		if not account or frappe.db.exists(doctype, f"{title} - {abbr}"):
			continue
		frappe.get_doc({
			"doctype": doctype, "title": title, "company": company, "is_default": 1,
			"taxes": [{"charge_type": "On Net Total", "account_head": account, "rate": 10,
				"description": "부가가치세 10%"}],
		}).insert(ignore_permissions=True)
