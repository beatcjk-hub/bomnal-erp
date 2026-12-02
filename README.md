# bomnal-erp

봄날주방관리 통합 ERP. ERPNext v16을 기반으로, 현장(Project) 중심으로 손익을 관리합니다.

| 폴더 | 내용 |
| --- | --- |
| `bomnal/` | ERPNext 커스텀 앱 (Frappe). ERPNext 원본은 수정하지 않음 |
| `web/` | Next.js 화면 (현장 손익, 직원 보고, 일정). ERPNext REST API 사용 |

## 지금 들어 있는 기능

- 매입·매출 문서(발주, 매입, 수주, 청구)는 현장 없이 제출할 수 없음
- 매입·청구 제출/취소 시 현장 손익(청구액, 매입원가, 이익률) 자동 재계산
- `web/`: 현장별 손익 목록 화면 (예상 원가 초과 현장 빨간색)

## 설치

1. ERPNext: [frappe_docker](https://github.com/frappe/frappe_docker)로 설치
2. 커스텀 앱: `bench get-app <이 저장소 주소>` 후 `bench --site <사이트> install-app bomnal`
3. 화면: `cd web && cp .env.example .env.local` → ERPNext API 키 입력 → `npm install && npm run dev`

## 결정 사항

- 서버: 직접 운영 (클라우드 서버 + Docker)
- 시작 기준일: 2027-01-01 (거래처·품목·미수/미지급 잔액만 이관)
- 오래 거래 없는 미지급 49곳: 정리하지 않고 미처리 잔액으로 이관
