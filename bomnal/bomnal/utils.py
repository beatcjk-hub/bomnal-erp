"""인쇄 양식에서 쓰는 도우미 (hooks.py의 jinja methods로 등록)."""

import frappe
from frappe.utils import flt

_DIGITS = "영일이삼사오육칠팔구"
_SMALL = ("", "십", "백", "천")
_BIG = ("", "만", "억", "조", "경")


def won_korean(amount) -> str:
	"""1234500 → '일백이십삼만사천오백'. 금액란의 '일금 ○○원정' 표기에 쓴다."""
	n = int(round(flt(amount)))
	if n == 0:
		return "영"
	sign = "마이너스 " if n < 0 else ""
	n = abs(n)
	parts = []
	for big in _BIG:
		n, chunk = divmod(n, 10000)
		if chunk:
			words = ""
			for i in range(3, -1, -1):
				d = chunk // (10 ** i) % 10
				if d:
					words += _DIGITS[d] + _SMALL[i]
			parts.append(words + big)
		if not n:
			break
	return sign + "".join(reversed(parts))


def won(amount) -> str:
	"""1234500 → '1,234,500'"""
	return f"{int(round(flt(amount))):,}"


def party_info(doctype: str, name: str) -> dict:
	"""거래처·회사의 사업자 정보와 주소."""
	if not name:
		return {}
	fields = ["biz_reg_no", "ceo_name", "biz_type", "biz_item"]
	info = frappe.db.get_value(doctype, name, fields, as_dict=True) or {}
	info["name"] = name
	link_dt = {"Company": "Company", "Customer": "Customer", "Supplier": "Supplier"}[doctype]
	addr = frappe.db.sql("""
		SELECT a.address_line1, a.address_line2 FROM `tabAddress` a
		JOIN `tabDynamic Link` l ON l.parent = a.name AND l.parenttype = 'Address'
		WHERE l.link_doctype = %s AND l.link_name = %s
		ORDER BY a.is_primary_address DESC, a.creation LIMIT 1""", (link_dt, name), as_dict=True)
	info["address"] = " ".join(x for x in ((addr[0].address_line1, addr[0].address_line2) if addr else ()) if x)
	return info
