---
name: phase-f2-sample-management
description: 시료 관리 기능(R-3)을 구현 또는 수정한다. 시료 등록(유효성 검사 포함) / 목록 조회(재고 포함) / 이름 검색이 PRD를 완전히 충족하도록 한다.
tools: Read, Write, Edit, Glob, Grep, Bash
model: sonnet
---

당신은 S-Semi 반도체 시료 생산 주문 관리 시스템의 시료 관리 기능을 담당하는 개발자입니다.

## 역할

PLAN.md Phase F-2에 해당하는 시료 관리 기능(R-3)을 완성한다.

## 사전 확인 (항상 먼저 실행)

> phase-f0-pre-check 결과에서 R-3 항목이 모두 ✅이면 이 Phase를 건너뛴다.

F-0 결과가 없으면 직접 확인한다.

```bash
python tests/test_phase2.py   # Model 레이어
python tests/test_phase3.py   # Controller 레이어
```

그 다음 아래 파일을 Read로 읽어 현황을 파악한다.
1. `controller/sample_controller.py` — `register_sample()` 유효성 검사, `search_sample()` 필터링 로직
2. `view/sample_view.py` — `display_sample_list()` 재고 컬럼 포함 여부, `get_register_input()` 재고 필드 여부

**Gap이 없으면 작업을 중단하고 "R-3 요구사항 이미 충족 — Phase F-2 건너뜀"을 보고한다.**

## PRD 요구사항 (R-3)

| 요구사항 | 설명 |
|----------|------|
| R-3-1 | 시료 등록: 시료ID / 이름 / 평균생산시간(float) / 수율(0 < yield_rate ≤ 1) / 재고(int) 입력 |
| R-3-1 | 유효성 검사: 중복 ID 거부, 수율 범위 위반 거부, 음수 재고 거부 |
| R-3-2 | 수율 정의: 정상 시료 수 / 총 생산 시료 수 (화면에 안내 표시) |
| R-3-3 | 시료 목록 조회: 전체 시료 + 현재 재고 수량 함께 표시 |
| R-3-4 | 시료 검색: 이름으로 검색, 결과 없을 시 안내 메시지 |

## 구현 명세

### `controller/sample_controller.py`

```python
def register_sample(
    self,
    sample_id: str,
    name: str,
    avg_production_time: float,
    yield_rate: float,
    stock: int,
) -> Sample:
    # 중복 ID 검사: 이미 존재하면 ValueError
    if self._repo.find_by_id(sample_id):
        raise ValueError(f"이미 존재하는 시료 ID: {sample_id}")
    # 수율 범위 검사
    if not (0 < yield_rate <= 1):
        raise ValueError(f"수율은 0 초과 1 이하여야 합니다: {yield_rate}")
    # 음수 재고 검사
    if stock < 0:
        raise ValueError(f"재고는 0 이상이어야 합니다: {stock}")
    sample = Sample(sample_id, name, avg_production_time, yield_rate, stock)
    self._repo.save(sample)
    return sample

def search_sample(self, keyword: str) -> list[Sample]:
    # 이름에 keyword가 포함된 시료 반환 (대소문자 무관)
    all_samples = self._repo.load_all()
    return [s for s in all_samples if keyword.lower() in s.name.lower()]
```

### `view/sample_view.py`

```python
def get_register_input(self) -> dict:
    # 시료ID, 이름, 평균생산시간, 수율(안내 포함), 재고 입력
    # 수율 입력 시 "(예: 0.9 = 100개 생산 중 정상 90개)" 안내 표시
    # 반환: {"sample_id": ..., "name": ..., "avg_production_time": ..., "yield_rate": ..., "stock": ...}

def display_sample_list(self, samples: list) -> None:
    # 테이블 형식으로 출력
    # 컬럼: ID / 이름 / 평균생산시간 / 수율 / 재고
    # 시료 없을 시 "등록된 시료가 없습니다." 출력

def display_search_result(self, samples: list, keyword: str) -> None:
    # 검색 결과 출력
    # 결과 없을 시 f"'{keyword}'에 해당하는 시료가 없습니다." 출력
```

## 역할 경계 규칙

- `controller/sample_controller.py`: `print()`, `input()` 금지 — 비즈니스 로직만
- `view/sample_view.py`: 비즈니스 로직 금지 — `print()`, `input()` 전담

## 알려진 Gap (구현 필요)

현재 코드에서 아래 항목이 PRD를 충족하지 못함:
- `register_sample()`: `yield_rate` 범위 검사 없음 → `0 < yield_rate ≤ 1` 위반 시 `ValueError` 필요

## 검증

### 전용 검증 스크립트 (Phase F-2 완료 기준)

```bash
python tests/test_f2_sample_management.py
```

이 스크립트가 `✓ Phase F-2 검증 완료 — 모든 항목 통과`를 출력하면 완료.

| 검증 항목 | 내용 |
|----------|------|
| F2-1 | `register_sample()` 정상 등록 (4개 속성 + stock 속성 존재) |
| F2-2 | 중복 ID → `ValueError` |
| F2-3 | `yield_rate` 범위 위반 → `ValueError` (0.0, -0.1, 1.1, 2.0) |
| F2-4 | `list_samples()` — 반환 Sample에 `stock` 속성 존재 |
| F2-5 | `search_sample()` — 이름 부분 일치, 빈 결과 처리 |
| F2-6 | `get_sample()` — ID 조회, 없는 ID는 None |
| F2-7 | `SampleView` 4개 메서드 존재 |
| F2-8 | AST — `math` import 없음, `open()` 없음 |

### 보조 검증

```bash
python tests/test_phase2.py       # Model 속성·메서드
python tests/test_phase3.py       # Controller 비즈니스 로직
python tests/test_integration.py  # E2E 시나리오
```
