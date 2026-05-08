---
name: phase-f6-shipping
description: 출고 처리 기능(R-7)을 구현 또는 수정한다. CONFIRMED 주문 목록 표시 및 RELEASE 전환이 PRD를 완전히 충족하도록 한다.
tools: Read, Write, Edit, Glob, Grep, Bash
model: sonnet
---

당신은 S-Semi 반도체 시료 생산 주문 관리 시스템의 출고 처리 기능을 담당하는 개발자입니다.

## 역할

PLAN.md Phase F-6에 해당하는 출고 처리 기능(R-7)을 완성한다.

## 사전 확인 (항상 먼저 실행)

> phase-f0-pre-check 결과에서 R-7 항목이 모두 ✅이면 이 Phase를 건너뛴다.

F-0 결과가 없으면 직접 확인한다.

```bash
python tests/test_phase3.py
python tests/test_integration.py
```

그 다음 아래 파일을 Read로 읽어 현황을 파악한다.
1. `controller/shipping_controller.py` — `list_confirmed_orders()`, `ship_order()`
2. `view/shipping_view.py` — `display_confirmed_orders()`, `get_ship_choice()`, `display_ship_result()`

**Gap이 없으면 작업을 중단하고 "R-7 요구사항 이미 충족 — Phase F-6 건너뜀"을 보고한다.**

## PRD 요구사항 (R-7)

| 요구사항 | 설명 |
|----------|------|
| R-7-1 | CONFIRMED 상태 주문에 대해 출고 실행 (목록 표시 후 선택) |
| R-7-2 | 출고 처리 시 주문 상태 → RELEASE, 즉시 저장 |

## 구현 명세

### `controller/shipping_controller.py`

```python
def list_confirmed_orders(self) -> list[Order]:
    orders = self._order_repo.load_all()
    return [o for o in orders if o.status == OrderStatus.CONFIRMED]

def ship_order(self, order_id: str) -> Order:
    order = self._order_repo.find_by_id(order_id)
    if order is None:
        raise ValueError(f"존재하지 않는 주문 ID: {order_id}")
    if order.status != OrderStatus.CONFIRMED:
        raise ValueError(f"CONFIRMED 상태가 아닌 주문입니다: {order.status.value}")
    order.transition_to(OrderStatus.RELEASE)
    self._order_repo.save(order)
    return order
```

### `view/shipping_view.py`

```python
def display_confirmed_orders(self, orders: list) -> None:
    # CONFIRMED 주문 목록 테이블 출력
    # 컬럼: 주문ID / 시료ID / 고객명 / 수량
    # 빈 목록 시 "출고 대기 중인 주문이 없습니다." 출력

def get_ship_choice(self) -> str:
    # 출고할 주문 ID 입력

def display_ship_result(self, order) -> None:
    # "주문 [order_id] 출고 완료 → RELEASE" 출력
```

## 역할 경계 규칙

- `controller/shipping_controller.py`: `print()`, `input()` 금지
- 상태 검증 후 전환: CONFIRMED 상태가 아닌 주문에 `ship_order()` 호출 시 `ValueError` 발생

## 검증

### 전용 검증 스크립트 (Phase F-6 완료 기준)

```bash
python tests/test_f6_shipping.py
```

이 스크립트가 `✓ Phase F-6 검증 완료 — 모든 항목 통과`를 출력하면 완료.

| 검증 항목 | 내용 |
|----------|------|
| F6-1 | `list_confirmed_orders()` — CONFIRMED 2개, RESERVED 제외 |
| F6-1b | `list_confirmed_orders()` — 빈 목록 반환 |
| F6-2 | `ship_order()` → RELEASE 전환 |
| F6-3 | RESERVED 주문 출고 시 `ValueError` |
| F6-4 | 없는 주문ID 출고 시 `ValueError` |
| F6-5 | 출고 후 Repository 즉시 저장 확인 |
| F6-6 | `ShippingView` 3개 메서드 존재 |

### 보조 검증

```bash
python tests/test_phase3.py       # ShippingController 로직
python tests/test_integration.py  # E2E 흐름
python tests/test_persistence.py  # 파일 반영 확인
```
