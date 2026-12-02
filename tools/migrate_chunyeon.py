#!/usr/bin/env python3
"""천연경영(MySQL 백업) → ERPNext 이관 스크립트.

옮기는 것 (제안서 '천연경영 이관 계획' 기준)
  1. 거래처: 2024년 이후 거래가 있거나 잔액이 남은 곳
  2. 품목: 2024년 이후 매입·매출에 쓰인 상품 + 품목 분류
  3. 기초잔액: 거래처별 미지급금(매입처)·미수금(매출처)을 기준일 하루 전 날짜의
     기초 매입/매출 청구서로. 오래 거래 없는 곳도 정리하지 않고 '미처리'로 표시해 옮긴다.

옮기지 않는 것: 과거 거래 내역, 로그인 정보·서버 정보가 든 열과 표.

사용법
  1) 백업을 임시 MySQL/MariaDB에 복원:  mysql coltman < coltman.dat
  2) 환경변수 설정 (아래 ENV 참고)
  3) 미리보기:  python migrate_chunyeon.py --dry-run   → out/ 폴더에 CSV
  4) 실제 반영: python migrate_chunyeon.py
  여러 번 실행해도 천연경영 코드(legacy_code)로 이미 들어간 것은 건너뛴다.
"""

import argparse
import csv
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pymysql
import requests

ENV = {
	"LEGACY_DB_HOST": "127.0.0.1",
	"LEGACY_DB_PORT": "3306",
	"LEGACY_DB_USER": "root",
	"LEGACY_DB_PASSWORD": "",
	"LEGACY_DB_NAME": "coltman",
	"ERPNEXT_URL": "http://localhost:8080",
	"ERPNEXT_API_KEY": "",
	"ERPNEXT_API_SECRET": "",
	"ERPNEXT_COMPANY": "",
	"CUTOFF_DATE": "2027-01-01",  # 시작 기준일. 잔액은 그 전날 날짜로 들어간다.
	"ACTIVE_SINCE": "2024-01-01",  # 이 날 이후 거래가 있어야 '활성' 거래처·품목
}
cfg = {k: os.environ.get(k, v) for k, v in ENV.items()}

OPENING_ITEM = "기초잔액"
_W = (1, 3, 7, 1, 3, 7, 1, 3, 5)


def valid_biz_no(v):
	d = [int(c) for c in re.sub(r"\D", "", v or "")]
	if len(d) != 10:
		return False
	t = sum(a * b for a, b in zip(d, _W)) + (d[8] * 5) // 10
	return (10 - t % 10) % 10 == d[9]


# ---------- 천연경영 읽기 (필요한 열만 명시적으로 읽는다) ----------

def legacy():
	return pymysql.connect(
		host=cfg["LEGACY_DB_HOST"], port=int(cfg["LEGACY_DB_PORT"]), user=cfg["LEGACY_DB_USER"],
		password=cfg["LEGACY_DB_PASSWORD"], database=cfg["LEGACY_DB_NAME"], charset="utf8mb4",
		cursorclass=pymysql.cursors.DictCursor,
	)


def read_parties(db):
	since = cfg["ACTIVE_SINCE"]
	sql = """
		SELECT c.code, c.compname, c.ceoname, c.compsn, c.status, c.item, c.part,
		       c.telno1, c.hpno, c.email, c.addr1, c.addr2,
		       c.curn_baln_buy, c.curn_baln_sale,
		       GREATEST(IFNULL((SELECT MAX(dealdate) FROM buy b WHERE b.ccode=c.code), '1900-01-01'),
		                IFNULL((SELECT MAX(dealdate) FROM sale s WHERE s.ccode=c.code), '1900-01-01')) AS last_deal
		FROM customer c
	"""
	with db.cursor() as cur:
		cur.execute(sql)
		rows = cur.fetchall()
	out = []
	for r in rows:
		active = str(r["last_deal"]) >= since
		has_baln = (r["curn_baln_buy"] or 0) != 0 or (r["curn_baln_sale"] or 0) != 0
		if active or has_baln:
			r["active"] = active
			out.append(r)
	return out


def read_items(db):
	sql = """
		SELECT p.code, p.name, p.norm, p.unit, p.taxmode, IFNULL(c.name, '기타') AS group_name
		FROM product_m p
		LEFT JOIN pclass c ON c.code = p.classcode
		WHERE p.code IN (
			SELECT pcode FROM buy WHERE dealdate >= %(s)s
			UNION SELECT pcode FROM sale WHERE dealdate >= %(s)s)
	"""
	with db.cursor() as cur:
		cur.execute(sql, {"s": cfg["ACTIVE_SINCE"]})
		return cur.fetchall()


# ---------- ERPNext 쓰기 ----------

class ERP:
	def __init__(self, dry):
		self.dry = dry
		self.s = requests.Session()
		self.s.headers["Authorization"] = f"token {cfg['ERPNEXT_API_KEY']}:{cfg['ERPNEXT_API_SECRET']}"
		self.base = cfg["ERPNEXT_URL"].rstrip("/") + "/api"

	def exists(self, doctype, filters):
		r = self.s.get(f"{self.base}/resource/{doctype}",
			params={"filters": json.dumps(filters), "limit_page_length": 1})
		r.raise_for_status()
		return bool(r.json()["data"])

	def insert(self, doc):
		if self.dry:
			return {"name": "(dry-run)"}
		r = self.s.post(f"{self.base}/resource/{doc['doctype']}", json=doc)
		if not r.ok:
			raise RuntimeError(f"{doc['doctype']} 저장 실패: {r.text[:300]}")
		return r.json()["data"]

	def first(self, doctype, filters):
		r = self.s.get(f"{self.base}/resource/{doctype}",
			params={"filters": json.dumps(filters), "limit_page_length": 1})
		r.raise_for_status()
		d = r.json()["data"]
		return d[0]["name"] if d else None


def party_doc(doctype, r, group):
	name_field = "customer_name" if doctype == "Customer" else "supplier_name"
	biz = (r["compsn"] or "").strip()
	doc = {
		"doctype": doctype,
		name_field: r["compname"].strip(),
		("customer_group" if doctype == "Customer" else "supplier_group"): group,
		"legacy_code": r["code"],
		"ceo_name": (r["ceoname"] or "").strip() or None,
		"biz_type": (r["status"] or "").strip() or None,
		"biz_item": (r["item"] or "").strip() or None,
		"mobile_no": (r["hpno"] or "").strip() or None,
		"disabled": 0,
	}
	if biz and valid_biz_no(biz):
		doc["biz_reg_no"] = biz
	elif biz:
		doc["tax_id"] = biz  # 검증식에 안 맞는 번호는 원본 그대로 보관
	if doctype == "Customer":
		doc["customer_type"] = "Company"
	return doc


def main():
	ap = argparse.ArgumentParser()
	ap.add_argument("--dry-run", action="store_true", help="ERPNext에 쓰지 않고 out/ 에 CSV만 만든다")
	args = ap.parse_args()

	cutoff = date.fromisoformat(cfg["CUTOFF_DATE"])
	opening_date = (cutoff - timedelta(days=1)).isoformat()
	erp = ERP(args.dry_run)
	out = Path(__file__).with_name("out")
	out.mkdir(exist_ok=True)

	db = legacy()
	parties = read_parties(db)
	items = read_items(db)

	company = cfg["ERPNEXT_COMPANY"]
	cust_group = erp.first("Customer Group", [["is_group", "=", 0]]) or "Commercial"
	supp_group = erp.first("Supplier Group", [["is_group", "=", 0]]) or "Distributor"
	abbr_company = erp.s.get(f"{erp.base}/resource/Company/{company}").json()["data"]
	abbr = abbr_company["abbr"]
	opening_acc = f"Temporary Opening - {abbr}"

	# 1. 품목
	if not erp.exists("Item", [["item_code", "=", OPENING_ITEM]]):
		erp.insert({"doctype": "Item", "item_code": OPENING_ITEM, "item_name": "천연경영 이월 잔액",
			"item_group": "Services" if erp.exists("Item Group", [["name", "=", "Services"]]) else "All Item Groups",
			"stock_uom": "Nos", "is_stock_item": 0})
	item_rows = []
	for it in items:
		group = it["group_name"].strip() or "기타"
		if not erp.exists("Item Group", [["name", "=", group]]):
			erp.insert({"doctype": "Item Group", "item_group_name": group, "parent_item_group": "All Item Groups"})
		status = "skip"
		if not erp.exists("Item", [["legacy_code", "=", it["code"]]]):
			erp.insert({"doctype": "Item", "item_code": f"P{it['code']}", "item_name": it["name"][:140],
				"description": " ".join(x for x in (it["name"], it["norm"]) if x), "item_group": group,
				"stock_uom": "Nos", "is_stock_item": 0, "legacy_code": it["code"]})
			status = "new"
		item_rows.append({"천연경영코드": it["code"], "품명": it["name"], "규격": it["norm"], "분류": group, "처리": status})

	# 2. 거래처 + 3. 기초잔액
	party_rows = []
	for r in parties:
		buy_baln = float(r["curn_baln_buy"] or 0)
		sale_baln = float(r["curn_baln_sale"] or 0)
		part = int(r["part"] or 0)
		targets = []
		if part in (0, 2) or buy_baln:
			targets.append(("Supplier", supp_group, buy_baln))
		if part in (1, 2) or sale_baln:
			targets.append(("Customer", cust_group, sale_baln))
		for doctype, group, baln in targets:
			name = erp.first(doctype, [["legacy_code", "=", r["code"]]])
			status = "skip"
			if not name:
				name = erp.insert(party_doc(doctype, r, group))["name"]
				status = "new"
			note = "" if r["active"] else "장기 미거래 · 미처리 (정리하지 않고 이관)"
			if baln:
				inv_type = "Purchase Invoice" if doctype == "Supplier" else "Sales Invoice"
				remark = f"천연경영 이월 잔액 ({r['code']}) {note}".strip()
				if baln > 0 and not erp.exists(inv_type, [[doctype.lower(), "=", name], ["is_opening", "=", "Yes"]]):
					acc_field = "expense_account" if doctype == "Supplier" else "income_account"
					erp.insert({
						"doctype": inv_type, doctype.lower(): name, "company": company,
						"is_opening": "Yes", "posting_date": opening_date, "set_posting_time": 1,
						"due_date": opening_date, "docstatus": 1, "remarks": remark,
						"items": [{"item_code": OPENING_ITEM, "qty": 1, "rate": baln, acc_field: opening_acc}],
					})
				elif baln < 0 and not erp.exists("Journal Entry", [["user_remark", "=", remark]]):
					# 선급·선수(마이너스 잔액)는 청구서로 못 만들어 분개로 넣는다
					party_acc = f"Creditors - {abbr}" if doctype == "Supplier" else f"Debtors - {abbr}"
					amt = abs(baln)
					side_party = {"debit_in_account_currency": amt} if doctype == "Supplier" else {"credit_in_account_currency": amt}
					side_open = {"credit_in_account_currency": amt} if doctype == "Supplier" else {"debit_in_account_currency": amt}
					erp.insert({
						"doctype": "Journal Entry", "voucher_type": "Opening Entry", "is_opening": "Yes",
						"company": company, "posting_date": opening_date, "docstatus": 1, "user_remark": remark,
						"accounts": [
							{"account": party_acc, "party_type": doctype, "party": name, **side_party},
							{"account": opening_acc, **side_open},
						],
					})
			party_rows.append({"천연경영코드": r["code"], "상호": r["compname"], "구분": doctype,
				"사업자번호": r["compsn"], "최근거래": r["last_deal"], "이월잔액": int(baln),
				"비고": note, "처리": status})

	for fname, rows in (("parties.csv", party_rows), ("items.csv", item_rows)):
		if rows:
			with open(out / fname, "w", newline="", encoding="utf-8-sig") as f:
				w = csv.DictWriter(f, fieldnames=list(rows[0]))
				w.writeheader()
				w.writerows(rows)

	sup = sum(x["이월잔액"] for x in party_rows if x["구분"] == "Supplier")
	cus = sum(x["이월잔액"] for x in party_rows if x["구분"] == "Customer")
	print(f"거래처 {len(party_rows)}건, 품목 {len(item_rows)}건")
	print(f"미지급 이월 {sup:,}원 / 미수 이월 {cus:,}원 (기준일 {opening_date})")
	print(f"{'미리보기' if args.dry_run else '반영'} 완료. 상세: {out}/")


if __name__ == "__main__":
	sys.exit(main())
