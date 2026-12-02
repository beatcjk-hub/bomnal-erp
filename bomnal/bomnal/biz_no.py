"""사업자등록번호 검증."""

import re

import frappe
from frappe import _

_WEIGHTS = (1, 3, 7, 1, 3, 7, 1, 3, 5)


def normalize(value: str | None) -> str:
	return re.sub(r"\D", "", value or "")


def is_valid(value: str | None) -> bool:
	"""국세청 검증식으로 10자리 사업자등록번호를 확인한다."""
	d = [int(c) for c in normalize(value)]
	if len(d) != 10:
		return False
	total = sum(a * b for a, b in zip(d, _WEIGHTS))
	total += (d[8] * 5) // 10
	return (10 - total % 10) % 10 == d[9]


def fmt(value: str) -> str:
	n = normalize(value)
	return f"{n[:3]}-{n[3:5]}-{n[5:]}"


def validate(doc, method=None):
	"""거래처 저장 시 사업자등록번호 형식을 맞추고 검증한다."""
	if not doc.get("biz_reg_no"):
		return
	if not is_valid(doc.biz_reg_no):
		frappe.throw(_("사업자등록번호 {0}가 올바르지 않습니다.").format(doc.biz_reg_no), title=_("사업자등록번호 오류"))
	doc.biz_reg_no = fmt(doc.biz_reg_no)
