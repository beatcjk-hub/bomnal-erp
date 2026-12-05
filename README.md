# bomnal-erp

봄날주방관리 통합 ERP. ERPNext v16을 기반으로, 현장(Project) 중심으로 손익을 관리합니다.

| 폴더 | 내용 |
| --- | --- |
| `bomnal/` | ERPNext 커스텀 앱 (Frappe). ERPNext 원본은 수정하지 않음 |
| `web/` | Next.js 화면 (현장 손익, 직원 보고, 일정). ERPNext REST API 사용 |

## 지금 들어 있는 기능

- 매입·매출 문서(발주, 매입, 수주, 청구)는 현장 없이 제출할 수 없음
- 매입·청구 제출/취소 시 현장 손익(청구액, 매입원가, 이익률) 자동 재계산
- 거래처 사업자등록번호 검증(국세청 검증식)과 자동 서식(000-00-00000), 대표자·업태·종목 필드
- 부가세 10% 매출/매입 세금 템플릿과 부가세예수금·부가세대급금 계정 자동 생성. API로 만든 문서에도 세금 줄 자동 적용
- 매입·지급·분개에 "자금 출처"(법인카드, 법인계좌, 현금 전도금, 직원 개인 선지출)
- 문서 머리의 현장을 품목 줄에 자동 복사 (현장 원가 누락 방지)
- 현장 손익 API `bomnal.api.site_pnl`: 계약 매출(본계약 + 추가공사 − 감액), 청구·입금·미청구, 원가 구분별(자재비·외주비·경비·인건비), 예상 원가 대비
- 견적에 현장 지정 → 수주로 바꾸면 현장이 그대로 넘어감. 수주에 계약 구분(본계약·추가공사·감액), 매입에 원가 구분
- 인쇄 양식 "봄날 견적서"(견적), "봄날 거래명세서"(매출 청구): 공급자·공급받는자 사업자 정보, 합계금액 한글 표기(일금 ○○원정)
- `web/`: 현장별 손익 대시보드(요약 + 목록 + 예상 원가 대비 막대)와 현장 상세(매출 구성, 원가 구성, 매입 내역)
- `tools/migrate_chunyeon.py`: 천연경영 백업 → 거래처·품목·기초잔액 이관 (`--dry-run`으로 미리보기, 여러 번 실행해도 중복 없음)

## 설치

1. ERPNext: [frappe_docker](https://github.com/frappe/frappe_docker)로 설치
2. 커스텀 앱: `bench get-app <이 저장소 주소>` 후 `bench --site <사이트> install-app bomnal`
3. 화면: `cd web && cp .env.example .env.local` → ERPNext API 키 입력 → `npm install && npm run dev`

## 천연경영 이관

1. 백업(.dat, MySQL 덤프)을 임시 MariaDB에 복원
2. `cd tools && pip install -r requirements.txt`
3. 환경변수(LEGACY_DB_*, ERPNEXT_*, ERPNEXT_COMPANY) 설정 후 `python migrate_chunyeon.py --dry-run` → `tools/out/*.csv` 확인
4. `python migrate_chunyeon.py`로 반영. 로그인·서버 정보 열은 읽지 않음

## 결정 사항

- 서버: 직접 운영 (클라우드 서버 + Docker)
- 시작 기준일: 2027-01-01 (거래처·품목·미수/미지급 잔액만 이관)
- 오래 거래 없는 미지급 49곳: 정리하지 않고 미처리 잔액으로 이관
