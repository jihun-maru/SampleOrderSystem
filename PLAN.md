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

### Phase F-0: 사전 구현 현황 검증 ← **항상 먼저 실행**

#### 목적

4차 POC를 통해 이미 구현된 코드가 많으므로, 각 Phase를 시작하기 전에
**기존 구현 상태를 먼저 확인**하여 중복 작업을 방지한다.
Gap이 없는 항목은 ✅로 표시하고 해당 Phase를 건너뛴다.

#### Step 1. 기존 테스트 스위트 전체 실행

아래 명령을 순서대로 실행하여 현재 통과/실패 현황을 파악한다.

```bash
# 1차~2차 POC (MVC + 영속성)
python tests/test_phase1.py
python tests/test_phase2.py
python tests/test_phase3.py
python tests/test_phase4.py
python tests/test_integration.py
python tests/test_persistence.py
python tests/test_final.py

# 3차 POC (모니터링 도구)
python tests/test_phase12.py
python tests/test_monitor.py
python tests/test_monitor_final.py

# 4차 POC (더미 데이터 도구)
python tests/test_dummy_d1.py
python tests/test_dummy_d2.py
python tests/test_dummy.py
python tests/test_dummy_final.py
```

판정: 모든 테스트가 `[PASS]`이면 해당 Phase는 이미 완성된 것으로 간주한다.

#### Step 2. PRD 요구사항 대비 구현 현황 확인 테이블

각 요구사항에 대해 아래 체크 방법으로 구현 여부를 직접 확인한다.

| 요구사항 | 확인 대상 파일 | 확인 방법 | 초기 상태 |
|----------|--------------|---------|--------|
| **R-2-1** 기능 선택 화면 | `view/main_menu_view.py` | `display_menu()` 메서드 존재 + 5개 메뉴 출력 확인 | ⬜ 미확인 |
| **R-2-2** 시료 요약 정보 | `view/main_menu_view.py` | `display_summary()` 메서드 존재 + 시료 수/재고 출력 확인 | ⬜ 미확인 |
| **R-2-3** 메뉴 5개 연결 | `main.py` | 시료관리/주문/모니터링/출고/생산 분기 로직 확인 | ⬜ 미확인 |
| **R-3-1** 시료 등록 | `controller/sample_controller.py` | `register_sample()` — 중복ID 검사·수율 범위·음수 재고 거부 확인 | ⬜ 미확인 |
| **R-3-3** 시료 목록 | `view/sample_view.py` | `display_sample_list()` — 재고 수량 컬럼 포함 확인 | ⬜ 미확인 |
| **R-3-4** 시료 검색 | `controller/sample_controller.py` | `search_sample()` — 이름 기반 필터링 확인 | ⬜ 미확인 |
| **R-4-1** 주문 접수 입력 | `view/order_view.py` | `get_order_input()` — 시료ID/고객명/수량 입력 확인 | ⬜ 미확인 |
| **R-4-2** RESERVED 초기 상태 | `controller/order_controller.py` | `place_order()` — `OrderStatus.RESERVED` 설정 확인 | ⬜ 미확인 |
| **R-5-1** RESERVED 목록 | `controller/order_controller.py` | `list_reserved_orders()` 확인 | ⬜ 미확인 |
| **R-5-2** 재고 충분 → CONFIRMED | `controller/order_controller.py` | `approve_order()` — `stock >= quantity` 분기 확인 | ⬜ 미확인 |
| **R-5-3** 재고 부족 → PRODUCING | `controller/order_controller.py` | `approve_order()` — `enqueue()` 호출 + PRODUCING 전환 확인 | ⬜ 미확인 |
| **R-5-4** 거절 → REJECTED | `controller/order_controller.py` | `reject_order()` — REJECTED 전환 확인 | ⬜ 미확인 |
| **R-6-1** 상태별 주문 수 | `controller/monitoring_controller.py` | `get_orders_by_status()` — REJECTED 제외 4개 상태 확인 | ⬜ 미확인 |
| **R-6-3~5** 재고 상태 표기 | `controller/monitoring_controller.py` | `get_stock_status()` — 여유/부족/고갈 판정 로직 확인 | ⬜ 미확인 |
| **R-7-1** CONFIRMED 목록 | `controller/shipping_controller.py` | `list_confirmed_orders()` 확인 | ⬜ 미확인 |
| **R-7-2** 출고 → RELEASE | `controller/shipping_controller.py` | `ship_order()` — RELEASE 전환 확인 | ⬜ 미확인 |
| **R-8-1** 실생산량 계산식 | `model/production_line.py` | `enqueue()` — `ceil(부족분 / (yield_rate * 0.9))` 정확히 구현 여부 | ⬜ 미확인 |
| **R-8-2** 총생산시간 계산식 | `model/production_line.py` | `enqueue()` — `avg_production_time * actual_qty` 확인 | ⬜ 미확인 |
| **R-8-3** 생산 완료 → CONFIRMED | `controller/production_controller.py` | `advance_production()` — 상태 전환 + 다음 작업 자동 시작 확인 | ⬜ 미확인 |
| **R-8-4** 생산 현황 표시 | `view/production_view.py` | `display_current_production()` — 주문 정보·생산량 포함 확인 | ⬜ 미확인 |
| **R-8-5** 대기 큐 FIFO | `model/production_line.py` | `deque` 사용 확인, `get_waiting_jobs()` 확인 | ⬜ 미확인 |

#### Step 3. Gap 분석 결과에 따른 작업 결정

확인 후 각 항목을 아래 중 하나로 분류한다.

| 판정 | 의미 | 후속 조치 |
|------|------|----------|
| ✅ 구현 완료 | 코드 존재 + 로직 정확 + 테스트 통과 | 해당 체크리스트 항목 건너뜀 |
| ⚠️ 부분 구현 | 코드는 있으나 PRD 조건 일부 불충족 | 해당 항목만 수정 |
| ❌ 미구현 | 코드 없음 또는 빈 껍데기 | 해당 Phase 구현 진행 |

> **작업 원칙:** Step 2 테이블의 모든 항목이 ✅이면 해당 Phase 전체를 건너뛴다.
> ⚠️/❌ 항목만 선별하여 최소 범위로 수정/구현한다.

---

### Phase F-1: 메인 메뉴 (R-2 대응)

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-2 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| `display_menu()` 존재 및 5개 메뉴 출력 | `view/main_menu_view.py` | 메뉴 번호 1~5 + 이름 표시 여부 |
| `display_summary()` 존재 및 시료 요약 | `view/main_menu_view.py` | 시료 수·총 재고 등 요약 정보 포함 여부 |
| 5개 서브메뉴 분기 | `main.py` | `while` 루프 + 각 메뉴 분기(`1`~`5` 또는 `q`) |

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

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-3 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| `register_sample()` 유효성 검사 | `controller/sample_controller.py` | 중복 ID 거부, 수율 범위(0 < yield_rate ≤ 1) 검사, 음수 재고 거부 |
| `display_sample_list()` 재고 포함 | `view/sample_view.py` | 재고 수량 컬럼이 테이블에 포함되는지 |
| `search_sample()` 이름 검색 | `controller/sample_controller.py` | 이름 부분 일치 필터링 동작 여부 |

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

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-4·R-5 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| `place_order()` 입력 검증 | `controller/order_controller.py` | 존재하지 않는 시료ID 거부, 빈 고객명 거부, 양수 수량 검사 |
| `place_order()` RESERVED 상태 | `controller/order_controller.py` | 생성된 Order의 status가 `OrderStatus.RESERVED`인지 |
| `approve_order()` 재고 충분 분기 | `controller/order_controller.py` | `stock >= quantity` 조건에서 재고 차감 + CONFIRMED 전환 |
| `approve_order()` 재고 부족 분기 | `controller/order_controller.py` | `stock < quantity` 조건에서 `enqueue()` 호출 + PRODUCING 전환 |
| `reject_order()` | `controller/order_controller.py` | REJECTED 전환 + 재고 변경 없음 확인 |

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

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-8 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| 실생산량 계산식 | `model/production_line.py` | `enqueue()` 내부에 `ceil(shortage / (yield_rate * 0.9))` 로직 존재 |
| 총생산시간 계산식 | `model/production_line.py` | `avg_production_time * actual_qty` 로직 존재 |
| 생산 완료 → CONFIRMED | `controller/production_controller.py` | `advance_production()` — PRODUCING→CONFIRMED + 재고 추가 + 다음 작업 자동 시작 |
| 생산 현황 표시 | `view/production_view.py` | `display_current_production()` — 주문 정보·생산량·총생산시간 포함 여부 |
| 대기 큐 FIFO | `model/production_line.py` | `deque` 사용 여부, `enqueue()`에서 현재 작업 없으면 즉시 current 설정 |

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

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-6 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| 상태별 주문 수 집계 | `controller/monitoring_controller.py` | `get_orders_by_status()` — RESERVED/PRODUCING/CONFIRMED/RELEASE 4개 반환, REJECTED 제외 |
| 재고 상태 판정 로직 | `controller/monitoring_controller.py` | `get_stock_status()` — 여유/부족/고갈 분기 조건이 PRD 정의와 일치하는지 |
| 활성 주문 기준 | `controller/monitoring_controller.py` | 여유/부족 판정 시 CONFIRMED+PRODUCING 주문 수량 합계를 기준으로 사용하는지 |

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

#### 사전 확인 절차
> Phase F-0 Step 2 결과로 R-7 항목이 모두 ✅이면 이 Phase를 건너뛴다.

| 확인 항목 | 파일 | 체크 포인트 |
|----------|------|-----------|
| `list_confirmed_orders()` | `controller/shipping_controller.py` | CONFIRMED 상태 주문만 필터링하여 반환 |
| `ship_order()` RELEASE 전환 | `controller/shipping_controller.py` | CONFIRMED → RELEASE 상태 전환 + OrderRepository 즉시 저장 |

#### 구현 목표
`controller/shipping_controller.py`와 `view/shipping_view.py`가 PRD를 완전히 충족하도록 구현한다.

#### 요구사항 체크리스트

- [ ] **R-7-1** CONFIRMED 상태 주문 목록 표시 (없으면 안내 메시지)
- [ ] **R-7-2** 출고 처리: 선택한 CONFIRMED 주문 → RELEASE 전환
- [ ] OrderRepository에 즉시 저장
- [ ] 잘못된 주문 선택 처리

---

### Phase F-7: 데이터 모니터링 도구 완성 (3차 POC 검증)

#### 사전 확인 절차
> `python tests/test_monitor_final.py` 전체 통과 시 이 Phase를 건너뛴다.

```bash
python tests/test_phase12.py    # monitor/ 패키지 구조·역할 경계
python tests/test_monitor.py    # 집계 로직 M-1~M-9
python tests/test_monitor_final.py  # 전체 통합
```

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

#### 사전 확인 절차
> `python tests/test_dummy_final.py` 전체 통과 시 이 Phase를 건너뛴다.

```bash
python tests/test_dummy_d1.py   # dummy/db/ 구조·연결·스키마·삽입
python tests/test_dummy_d2.py   # 생성기 3종 동작·계산식
python tests/test_dummy.py      # 단위 검증 D-1~D-9
python tests/test_dummy_final.py  # 전체 통합
```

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

### Phase F-0: 사전 구현 현황 검증
- [ ] Phase F 전용 검증 스크립트 실행 (test_f1~f6)
- [ ] 기존 POC 테스트 스위트 전체 실행 결과 확인
- [ ] PRD 요구사항 대비 현황 확인 테이블 작성 (✅/⚠️/❌)
- [ ] Gap 분석 완료 → 후속 Phase 범위 결정

### Phase F-1: 메인 메뉴
- [ ] `python tests/test_f1_main_menu.py` 전체 통과
- [ ] R-2-1: 기능별 선택 화면 (5개 메뉴)
- [ ] R-2-2: 전체 시료 요약 정보 표시
- [ ] R-2-3: 5개 메뉴 항목 정상 동작

### Phase F-2: 시료 관리
- [ ] `python tests/test_f2_sample_management.py` 전체 통과
- [ ] R-3-1: 시료 등록 (ID / 이름 / 평균생산시간 / 수율 + 유효성 검사)
  - **Gap**: `yield_rate` 범위 검사 미구현 → `SampleController.register_sample()` 수정 필요
- [ ] R-3-3: 시료 목록 조회 (재고 포함)
- [ ] R-3-4: 시료 검색 (이름/ID)

### Phase F-3: 주문 처리
- [ ] `python tests/test_f3_order_processing.py` 전체 통과
- [ ] R-4-1, R-4-2: 주문 접수 (RESERVED)
- [ ] R-5-1: RESERVED 목록 표시
- [ ] R-5-2: 재고 충분 승인 → CONFIRMED
- [ ] R-5-3: 재고 부족 승인 → PRODUCING + 생산 라인 등록
- [ ] R-5-4: 주문 거절 → REJECTED

### Phase F-4: 생산 라인
- [ ] `python tests/test_f4_production_line.py` 전체 통과
- [ ] R-8-1: 실생산량 계산식 (`ceil(부족분 / (수율 × 0.9))`)
- [ ] R-8-2: 총생산시간 계산식 (`평균생산시간 × 실생산량`)
- [ ] R-8-3: 생산 완료 → PRODUCING→CONFIRMED + 다음 작업 자동 시작
  - **Gap**: `advance_production()` 작업 없을 때 `ValueError` 미발생 → 수정 필요
- [ ] R-8-4: 현재 생산 현황 표시
- [ ] R-8-5: 대기 큐 (FIFO) 목록 표시

### Phase F-5: 모니터링
- [ ] `python tests/test_f5_monitoring.py` 전체 통과
- [ ] R-6-1: 상태별 주문 수 (REJECTED 제외)
- [ ] R-6-2: 시료별 재고 수량
- [ ] R-6-3~5: 재고 상태 표기 (여유/부족/고갈) — 경계값 정확

### Phase F-6: 출고 처리
- [ ] `python tests/test_f6_shipping.py` 전체 통과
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
