# PLAN.md — S-Semi 반도체 시료 생산 주문 관리 시스템 최종 구현 계획

## 목표

4차 POC를 통해 검증된 MVC + Repository + Monitor + Dummy 아키텍처를 기반으로,
모든 PRD 요구사항을 하나도 빠짐없이 구현하여 프로덕션 수준의 최종 시스템을 완성한다.

---

## 완료된 베이스라인

| POC | 범위 | 상태 |
|-----|------|------|
| 1차 | MVC 패키지 뼈대 + 인메모리 스켈레톤 (Phase 1~6) | ✅ 완료 |
| 2차 | JSON 파일 기반 Repository 영속성 (Phase 7~11) | ✅ 완료 |
| 3차 | 데이터 모니터링 도구 — 읽기 전용 대시보드 (Phase 12~14) | ✅ 완료 |
| 4차 | 더미 데이터 생성 도구 — SQLite DB 삽입 (Phase D-1~D-4) | ✅ 완료 |

---

## PRD 요구사항 정리

### R-1. 시스템 개요 (PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-1-1 | 콘솔 기반 Python 애플리케이션 |
| R-1-2 | 생산 라인은 하나이며 시료를 하나씩 생산 |
| R-1-3 | 주문이 들어온 시료에 대해서만 생산 |
| R-1-4 | 주문 상태: RESERVED → REJECTED / PRODUCING / CONFIRMED → RELEASE |
| R-1-5 | REJECTED는 정상 흐름 외 상태로 모니터링에서 제외 |

### R-2. 메인 메뉴 (mian-menu-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-2-1 | 기능별 선택 화면 Display |
| R-2-2 | 전체 시료에 대한 요약 정보 표시 |
| R-2-3 | 메뉴 항목: 시료관리 / 주문(접수·승인·거절) / 모니터링 / 출고처리 / 생산라인 |

### R-3. 시료 관리 (sample-management-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-3-1 | 시료 등록: 시료ID, 이름, 평균 생산시간, 수율, 재고 입력 |
| R-3-2 | 수율 정의: 정상적인 시료 수 / 총 생산 시료 수 (예: 0.9 = 90개/100개) |
| R-3-3 | 시료 목록 조회: 등록된 모든 시료 + 현재 재고 수량 함께 표시 |
| R-3-4 | 시료 검색: 이름 등 속성으로 특정 시료 검색 |

### R-4. 주문 접수 (sample-order-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-4-1 | 주문 생성: 시료ID + 고객명 + 주문수량 입력 |
| R-4-2 | 접수 시 주문 상태 = RESERVED |

### R-5. 주문 승인·거절 (order-judgment-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-5-1 | RESERVED 상태 주문 목록 표시 |
| R-5-2 | 주문 승인: 재고 충분(stock ≥ quantity) → 즉시 CONFIRMED |
| R-5-3 | 주문 승인: 재고 부족(stock < quantity) → 생산 라인 자동 등록 + PRODUCING |
| R-5-4 | 주문 거절: 즉시 REJECTED 전환 |

### R-6. 모니터링 (monitoring-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-6-1 | 상태별 주문 수 표시: RESERVED / PRODUCING / CONFIRMED / RELEASE (REJECTED 제외) |
| R-6-2 | 시료별 재고 수량 표시 |
| R-6-3 | 재고 상태 표기: 여유 (재고 ≥ CONFIRMED+PRODUCING 주문 합계) |
| R-6-4 | 재고 상태 표기: 부족 (0 < 재고 < 주문 합계) |
| R-6-5 | 재고 상태 표기: 고갈 (재고 = 0) |

### R-7. 출고 처리 (Shipping-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-7-1 | CONFIRMED 상태 주문에 대해 출고 실행 |
| R-7-2 | 출고 처리 시 주문 상태 → RELEASE |

### R-8. 생산 라인 (production line-PRD.md)

| 요구사항 | 설명 |
|----------|------|
| R-8-1 | 실생산량 = ceil(부족분 / (수율 × 0.9)) |
| R-8-2 | 총생산시간 = 평균생산시간 × 실생산량 |
| R-8-3 | 생산 완료 시 주문 상태 PRODUCING → CONFIRMED |
| R-8-4 | 현재 생산 중인 시료 정보 표시 (주문 정보, 현재까지의 생산량 등) |
| R-8-5 | 생산 대기 큐 목록 출력 (FIFO 전략) |

---

## 최종 구현 Phase

### Phase F-1: 메인 메뉴 (R-2 대응)

#### 구현 목표
`main.py`와 `view/main_menu_view.py`가 PRD 요구사항을 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-2-1** 기능별 선택 화면: 5개 메뉴 번호 + 이름 표시
- [ ] **R-2-2** 전체 시료 요약 정보: 시료 수, 총 재고, 진행 중인 주문 수 등 요약 표시
- [ ] **R-2-3** 메뉴 항목 5개 모두 구현: 시료관리 / 주문 / 모니터링 / 출고처리 / 생산라인
- [ ] 잘못된 입력 처리 (숫자 범위 외, 빈 입력)
- [ ] 종료 옵션 (`q` 또는 `0`)

---

### Phase F-2: 시료 관리 (R-3 대응)

#### 구현 목표
`controller/sample_controller.py`와 `view/sample_view.py`가 PRD 요구사항을 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-3-1** 시료 등록: 시료ID / 이름 / 평균생산시간(float) / 수율(0 < yield_rate ≤ 1) / 재고(int) 입력
- [ ] **R-3-1** 입력값 유효성 검사: 중복 ID, 수율 범위 초과, 음수 재고 등 거부
- [ ] **R-3-2** 수율 정의 표시 (등록 화면에 설명 제공)
- [ ] **R-3-3** 시료 목록 조회: 전체 시료 목록 + 각 시료의 현재 재고 수량 표시
- [ ] **R-3-4** 시료 검색: 이름(또는 ID)으로 검색 → 결과 없을 시 안내 메시지
- [ ] SampleRepository를 통해 데이터 영속화

---

### Phase F-3: 주문 처리 (R-4, R-5 대응)

#### 구현 목표
주문 접수부터 승인/거절까지의 전체 흐름이 PRD를 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

**주문 접수 (R-4)**
- [ ] **R-4-1** 시료ID 입력: 등록된 시료만 허용, 없으면 오류
- [ ] **R-4-1** 고객명 입력: 빈 값 거부
- [ ] **R-4-1** 주문 수량 입력: 양의 정수만 허용
- [ ] **R-4-2** 접수 완료 시 주문 상태 = RESERVED, OrderRepository에 저장

**주문 승인·거절 (R-5)**
- [ ] **R-5-1** RESERVED 목록: RESERVED 상태 주문 전체 표시 (없으면 안내 메시지)
- [ ] **R-5-2** 승인 — 재고 충분 분기: `stock >= quantity` → 재고 차감 + 상태 CONFIRMED
- [ ] **R-5-3** 승인 — 재고 부족 분기: `stock < quantity` → 생산 라인 자동 등록 + 상태 PRODUCING
  - 실생산량 = `ceil(부족분 / (수율 × 0.9))`
  - 총생산시간 = `평균생산시간 × 실생산량`
  - 큐에 작업 추가 (현재 작업 없으면 즉시 current로 설정)
- [ ] **R-5-4** 거절: 상태 REJECTED, 재고 변경 없음
- [ ] OrderRepository, SampleRepository, ProductionRepository 모두 즉시 저장

---

### Phase F-4: 생산 라인 (R-8 대응)

#### 구현 목표
`controller/production_controller.py`와 `view/production_view.py`가 PRD를 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-8-1** 실생산량 계산식 정확히 구현: `ceil(부족분 / (수율 × 0.9))`
- [ ] **R-8-2** 총생산시간 계산식 정확히 구현: `평균생산시간 × 실생산량`
- [ ] **R-8-3** 생산 완료 처리: `produced_qty >= actual_qty` 시 PRODUCING → CONFIRMED + 다음 큐 작업 자동 시작
- [ ] **R-8-4** 현재 생산 현황 표시: 주문 ID / 시료명 / 실생산량 / 현재 생산량 / 총 생산시간 등
- [ ] **R-8-5** 대기 큐 표시: FIFO 순서로 대기 중인 작업 목록 (없으면 안내 메시지)
- [ ] 생산 라인이 비어있을 때 적절한 안내 메시지 표시
- [ ] ProductionRepository를 통해 current_job + queue 영속화

---

### Phase F-5: 모니터링 (R-6 대응)

#### 구현 목표
`controller/monitoring_controller.py`와 `view/monitoring_view.py`가 PRD를 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-6-1** 상태별 주문 수 집계: RESERVED / PRODUCING / CONFIRMED / RELEASE 각각 건수 표시
- [ ] **R-6-1** REJECTED 주문 제외 확인
- [ ] **R-6-2** 시료별 재고 수량 표시
- [ ] **R-6-3** 여유 판정: `재고 ≥ CONFIRMED 주문 수량 합계 + PRODUCING 주문 수량 합계`
- [ ] **R-6-4** 부족 판정: `0 < 재고 < 주문 수량 합계`
- [ ] **R-6-5** 고갈 판정: `재고 = 0`
- [ ] 시료가 없을 때 / 주문이 없을 때 각각 안내 메시지

---

### Phase F-6: 출고 처리 (R-7 대응)

#### 구현 목표
`controller/shipping_controller.py`와 `view/shipping_view.py`가 PRD를 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-7-1** CONFIRMED 상태 주문 목록 표시 (없으면 안내 메시지)
- [ ] **R-7-2** 출고 처리: 선택한 CONFIRMED 주문 → RELEASE 전환
- [ ] OrderRepository에 즉시 저장
- [ ] 잘못된 주문 선택 처리

---

### Phase F-7: 데이터 모니터링 도구 완성 (3차 POC 검증)

#### 구현 목표
`monitor_app.py`와 `monitor/` 패키지가 PRD 요구사항을 완전히 충족하는지 검증한다.

#### 체크리스트

- [ ] 대시보드 단일 화면 표시: 헤더(툴 이름 + 갱신 시각) + 시료 재고 현황 + 주문 현황 + 생산 라인 현황
- [ ] 시료 재고 현황: ID / 이름 / 재고 수량 / 상태(여유·부족·고갈)
- [ ] 주문 현황: RESERVED / PRODUCING / CONFIRMED / RELEASE 상태별 건수
- [ ] 생산 라인 현황: 현재 작업 정보 + 대기열 목록
- [ ] 자동 갱신: 기본 5초 주기
- [ ] 수동 갱신: 키 입력으로 즉시 갱신
- [ ] 종료: `q` 입력 또는 Ctrl+C

---

### Phase F-8: 더미 데이터 도구 완성 (4차 POC 검증)

#### 구현 목표
`dummy_app.py`와 `dummy/` 패키지가 모든 요구사항을 충족하는지 검증한다.

#### 체크리스트

- [ ] 메뉴: 기본 세트(시료 5/주문 20) / 대용량 세트(시료 10/주문 100) / 직접 설정 / DB 초기화 후 재생성 / 종료
- [ ] Sample 생성기: SAMPLE_POOL 기반, 중복 없는 시료 생성
- [ ] Order 생성기: REJECTED 미포함, 상태 비율 설정 가능
- [ ] ProductionJob 생성기: PRODUCING 주문 연동, is_current 플래그 정확
- [ ] SQLite 스키마 자동 생성 + INSERT OR REPLACE (upsert)
- [ ] 삽입 결과 요약 출력 (레코드 수 + DB 경로)

---

### Phase F-9: 최종 통합 검증

#### 목표
전체 시스템의 E2E 시나리오를 검증하고, 모든 PRD 요구사항이 충족됨을 확인한다.

#### 검증 시나리오

| 시나리오 | 흐름 | 검증 항목 |
|----------|------|----------|
| S-1 | 시료 등록 → 주문 접수 → 재고 충분 승인 → 출고 | RESERVED→CONFIRMED→RELEASE 정상 흐름 |
| S-2 | 시료 등록 → 주문 접수 → 재고 부족 승인 → 생산 완료 → 출고 | RESERVED→PRODUCING→CONFIRMED→RELEASE + 생산 계산식 |
| S-3 | 주문 거절 | RESERVED→REJECTED, 모니터링에서 제외 확인 |
| S-4 | 복수 주문 + 생산 큐 FIFO 검증 | 큐 순서 보장, 완료 시 다음 작업 자동 시작 |
| S-5 | 재시작 후 데이터 유지 확인 | Repository 영속성, 상태 복원 정확성 |
| S-6 | 모니터링 재고 상태(여유/부족/고갈) 검증 | 각 조건 경계값 정확성 |

#### 검증 명령

```bash
# 기존 POC 테스트 전체 통과 확인
python tests/test_final.py
python tests/test_monitor_final.py
python tests/test_dummy_final.py

# 수동 E2E 확인
python main.py
python monitor_app.py
python dummy_app.py
```

---

## 의존성 흐름

```
main.py (관리 시스템)
  └─► Controller (유스케이스 조율)
        ├─► Model (상태 변경)
        ├─► Repository (영속화) ──► data/*.json
        └─► View (입출력)

monitor_app.py (모니터링 도구, 별도 프로세스)
  └─► MonitorController (읽기 전용 집계)
        └─► Repository (읽기 전용) ──► data/*.json
  └─► MonitorView (대시보드 출력)

dummy_app.py (더미 데이터 도구, 별도 프로세스)
  └─► SampleGenerator / OrderGenerator / ProductionGenerator
        └─► model.Sample / model.Order / model.OrderStatus (재사용)
  └─► DummyInserter
        └─► dummy/db/connection.py + schema.py ──► data/dummy.db
```

---

## 최종 완료 기준

| 항목 | 기준 |
|------|------|
| PRD 요구사항 | R-1-1 ~ R-8-5 전체 구현 확인 |
| 기존 테스트 | `test_final.py` / `test_monitor_final.py` / `test_dummy_final.py` 모두 통과 |
| E2E 시나리오 | S-1 ~ S-6 전체 통과 |
| 역할 경계 | AST 정적 검사 위반 없음 |
| 영속성 | 재시작 후 데이터 완전 복원 |
| 수동 실행 | `main.py` / `monitor_app.py` / `dummy_app.py` 정상 동작 확인 |

---

## 전체 체크리스트

### Phase F-1: 메인 메뉴
- [ ] R-2-1: 기능별 선택 화면 (5개 메뉴)
- [ ] R-2-2: 전체 시료 요약 정보 표시
- [ ] R-2-3: 5개 메뉴 항목 정상 동작

### Phase F-2: 시료 관리
- [ ] R-3-1: 시료 등록 (ID / 이름 / 평균생산시간 / 수율 / 재고 + 유효성 검사)
- [ ] R-3-3: 시료 목록 조회 (재고 포함)
- [ ] R-3-4: 시료 검색 (이름/ID)

### Phase F-3: 주문 처리
- [ ] R-4-1, R-4-2: 주문 접수 (RESERVED)
- [ ] R-5-1: RESERVED 목록 표시
- [ ] R-5-2: 재고 충분 승인 → CONFIRMED
- [ ] R-5-3: 재고 부족 승인 → PRODUCING + 생산 라인 등록
- [ ] R-5-4: 주문 거절 → REJECTED

### Phase F-4: 생산 라인
- [ ] R-8-1: 실생산량 계산식 (`ceil(부족분 / (수율 × 0.9))`)
- [ ] R-8-2: 총생산시간 계산식 (`평균생산시간 × 실생산량`)
- [ ] R-8-3: 생산 완료 → PRODUCING→CONFIRMED + 다음 작업 자동 시작
- [ ] R-8-4: 현재 생산 현황 표시
- [ ] R-8-5: 대기 큐 (FIFO) 목록 표시

### Phase F-5: 모니터링
- [ ] R-6-1: 상태별 주문 수 (REJECTED 제외)
- [ ] R-6-2: 시료별 재고 수량
- [ ] R-6-3~5: 재고 상태 표기 (여유/부족/고갈) — 경계값 정확

### Phase F-6: 출고 처리
- [ ] R-7-1: CONFIRMED 목록 표시
- [ ] R-7-2: 출고 처리 → RELEASE

### Phase F-7: 데이터 모니터링 도구
- [ ] 대시보드 + 자동/수동 갱신 + 종료

### Phase F-8: 더미 데이터 도구
- [ ] 생성 옵션 메뉴 + SQLite 삽입 + 결과 출력

### Phase F-9: 최종 통합 검증
- [ ] E2E 시나리오 S-1 ~ S-6 통과
- [ ] 기존 전체 테스트 통과 (`test_final.py`, `test_monitor_final.py`, `test_dummy_final.py`)
- [ ] 수동 실행 확인 (`main.py`, `monitor_app.py`, `dummy_app.py`)
