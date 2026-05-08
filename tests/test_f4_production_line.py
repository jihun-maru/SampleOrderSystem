"""
Phase F-4 검증 스크립트 — 생산 라인 (R-8)
실행: python tests/test_f4_production_line.py  (프로젝트 루트에서)

PRD 요구사항:
  R-8-1  실생산량 = ceil(부족분 / (수율 × 0.9))
  R-8-2  총생산시간 = 평균생산시간 × 실생산량
  R-8-3  생산 완료 시 PRODUCING → CONFIRMED + 다음 작업 자동 시작
  R-8-4  현재 생산 현황 표시 (주문 정보, 생산량 등)
  R-8-5  대기 큐 FIFO 전략
"""
import math
import os
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

PASS = "[PASS]"
FAIL = "[FAIL]"
_failures: list[str] = []


def check(condition: bool, message: str) -> None:
    if condition:
        print(f"{PASS} {message}")
    else:
        print(f"{FAIL} {message}")
        _failures.append(message)


def _make_sample(sid: str, name: str, avg_time: float, yield_rate: float, stock: int = 0):
    from model.sample import Sample
    s = Sample(sid, name, avg_time, yield_rate)
    if stock:
        s.add_stock(stock)
    return s


def _make_order(oid: str, sid: str, qty: int):
    from model.order import Order
    return Order(oid, sid, "테스트고객", qty)


def _setup_full(tmp: str):
    from controller.order_controller import OrderController
    from controller.production_controller import ProductionController
    from controller.sample_controller import SampleController
    from model.production_line import ProductionLine
    from persistence.order_repository import OrderRepository
    from persistence.production_repository import ProductionRepository
    from persistence.sample_repository import SampleRepository

    s_repo = SampleRepository(os.path.join(tmp, "samples.json"))
    o_repo = OrderRepository(os.path.join(tmp, "orders.json"))
    p_repo = ProductionRepository(os.path.join(tmp, "production.json"))
    line = ProductionLine()
    sc = SampleController(s_repo)
    oc = OrderController(o_repo, s_repo, line, p_repo)
    pc = ProductionController(line, o_repo, s_repo, p_repo)
    return sc, oc, pc, s_repo, o_repo, line


# ──────────────────────────────────────────────
# F4-1  실생산량 계산식 검증 (R-8-1)
# ──────────────────────────────────────────────
def test_actual_qty_formula():
    print("\n[F4-1] 실생산량 계산식: ceil(부족분 / (수율 × 0.9))")
    from model.production_line import ProductionLine

    cases = [
        # (재고, 주문수량, 수율, 평균생산시간, 기대 실생산량)
        (5,  20, 0.9,  2.5, math.ceil(15 / (0.9  * 0.9))),   # shortage=15
        (0,  10, 0.85, 3.0, math.ceil(10 / (0.85 * 0.9))),   # shortage=10
        (0,   1, 1.0,  1.0, math.ceil(1  / (1.0  * 0.9))),   # shortage=1, yield=1
        (50, 50, 0.8,  4.0, math.ceil(0  / (0.8  * 0.9))),   # shortage=0 → actual=0
    ]

    for stock, qty, yr, apt, expected in cases:
        sample = _make_sample("S_CALC", "테스트", apt, yr, stock)
        order  = _make_order("O_CALC", "S_CALC", qty)
        line   = ProductionLine()
        job    = line.enqueue(order, sample)

        # shortage=0 이면 actual_qty도 0이어야 하지만,
        # 실제로는 enqueue가 호출되지 않는 케이스에 가까움 (재고 충분)
        if expected == 0:
            check(job.actual_qty == 0,
                  f"shortage=0 → actual_qty=0 (stock={stock}, qty={qty})")
        else:
            check(job.actual_qty == expected,
                  f"actual_qty={expected} (stock={stock}, qty={qty}, yr={yr})")


# ──────────────────────────────────────────────
# F4-2  총생산시간 계산식 검증 (R-8-2)
# ──────────────────────────────────────────────
def test_total_time_formula():
    print("\n[F4-2] 총생산시간: avg_production_time × actual_qty")
    from model.production_line import ProductionLine

    sample = _make_sample("S001", "GaN 웨이퍼", 2.5, 0.9, 5)
    order  = _make_order("O001", "S001", 20)
    line   = ProductionLine()
    job    = line.enqueue(order, sample)

    expected_actual = math.ceil(15 / (0.9 * 0.9))
    expected_time   = 2.5 * expected_actual
    check(
        abs(job.total_time - expected_time) < 0.001,
        f"total_time={expected_time:.2f} (actual_qty={expected_actual})",
    )


# ──────────────────────────────────────────────
# F4-3  첫 번째 작업은 즉시 current로 설정
# ──────────────────────────────────────────────
def test_first_job_becomes_current():
    print("\n[F4-3] 첫 번째 작업 → current_job으로 즉시 설정")
    from model.production_line import ProductionLine

    sample = _make_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
    order  = _make_order("O001", "S001", 10)
    line   = ProductionLine()

    check(line.current_job is None, "초기 current_job = None")
    line.enqueue(order, sample)
    check(line.current_job is not None, "enqueue 후 current_job 설정됨")
    check(len(line.queue) == 0, "첫 작업은 큐에 들어가지 않음")


# ──────────────────────────────────────────────
# F4-4  FIFO 큐 순서 (R-8-5)
# ──────────────────────────────────────────────
def test_fifo_queue_order():
    print("\n[F4-4] FIFO 큐 순서 검증")
    from model.production_line import ProductionLine

    sample = _make_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
    o1 = _make_order("O001", "S001", 10)
    o2 = _make_order("O002", "S001", 15)
    o3 = _make_order("O003", "S001", 20)
    line = ProductionLine()

    line.enqueue(o1, sample)  # → current_job
    line.enqueue(o2, sample)  # → queue[0]
    line.enqueue(o3, sample)  # → queue[1]

    check(line.current_job.order.order_id == "O001", "current_job = O001 (첫 번째)")
    waiting = line.get_waiting_jobs()
    check(len(waiting) == 2, "대기 큐 크기 = 2")
    check(waiting[0].order.order_id == "O002", "대기 큐 첫 번째 = O002 (FIFO)")
    check(waiting[1].order.order_id == "O003", "대기 큐 두 번째 = O003 (FIFO)")


# ──────────────────────────────────────────────
# F4-5  생산 완료 → PRODUCING→CONFIRMED + 재고 추가 (R-8-3)
# ──────────────────────────────────────────────
def test_advance_production_confirms_order():
    print("\n[F4-5] 생산 완료 → PRODUCING→CONFIRMED + 재고 추가")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, pc, s_repo, o_repo, line = _setup_full(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        # 재고 0 → 부족 → PRODUCING

        order = oc.place_order("S001", "A연구소", 10)
        oc.approve_order(order.order_id)
        check(
            o_repo.find_by_id(order.order_id).status == OrderStatus.PRODUCING,
            "승인 후 PRODUCING 상태 확인",
        )

        actual_qty = line.current_job.actual_qty
        pc.advance_production()

        updated_order = o_repo.find_by_id(order.order_id)
        check(updated_order.status == OrderStatus.CONFIRMED, "생산 완료 → CONFIRMED")

        # 생산 완료: add_stock(actual_qty) 후 consume_stock(quantity)
        # 초과 생산분(actual_qty - quantity)만 재고에 잔류
        expected_stock = actual_qty - order.quantity
        updated_sample = s_repo.find_by_id("S001")
        check(
            updated_sample.stock == expected_stock,
            f"생산 완료 → 재고 = actual_qty({actual_qty}) - quantity({order.quantity}) = {expected_stock}",
        )


# ──────────────────────────────────────────────
# F4-6  생산 완료 후 다음 작업 자동 시작 (R-8-3)
# ──────────────────────────────────────────────
def test_advance_production_starts_next():
    print("\n[F4-6] 생산 완료 후 다음 작업 자동 시작")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, pc, s_repo, o_repo, line = _setup_full(tmp)

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        o1 = oc.place_order("S001", "A연구소", 10)
        o2 = oc.place_order("S001", "B팹리스", 15)
        oc.approve_order(o1.order_id)
        oc.approve_order(o2.order_id)

        check(len(line.get_waiting_jobs()) == 1, "생산 전 대기 큐 = 1개")
        pc.advance_production()
        check(line.current_job is not None, "첫 작업 완료 후 다음 작업 자동 시작")
        check(
            line.current_job.order.order_id == o2.order_id,
            "다음 작업 = O2 (FIFO 순서)",
        )
        check(len(line.get_waiting_jobs()) == 0, "다음 작업 시작 후 대기 큐 = 0")


# ──────────────────────────────────────────────
# F4-7  생산 작업 없을 때 advance_production() → ValueError
# ──────────────────────────────────────────────
def test_advance_production_no_job():
    print("\n[F4-7] 생산 작업 없을 때 advance_production() → ValueError")
    with tempfile.TemporaryDirectory() as tmp:
        _, _, pc, *_ = _setup_full(tmp)
        try:
            pc.advance_production()
            check(False, "작업 없을 때 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "작업 없을 때 ValueError 발생")
        except Exception as e:
            check(False, f"예상치 못한 예외: {e}")


# ──────────────────────────────────────────────
# F4-8  ProductionView 메서드 존재 (R-8-4, R-8-5)
# ──────────────────────────────────────────────
def test_production_view_methods():
    print("\n[F4-8] ProductionView 메서드 존재")
    try:
        from view.production_view import ProductionView
        view = ProductionView()
        for m in ("display_current_production", "display_waiting_queue"):
            check(callable(getattr(view, m, None)), f"ProductionView.{m}() 존재")
    except Exception as e:
        check(False, f"ProductionView import 실패: {e}")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-4 검증 — 생산 라인 (R-8)")
    print("=" * 54)

    test_actual_qty_formula()
    test_total_time_formula()
    test_first_job_becomes_current()
    test_fifo_queue_order()
    test_advance_production_confirms_order()
    test_advance_production_starts_next()
    test_advance_production_no_job()
    test_production_view_methods()

    print("\n" + "-" * 54)
    if _failures:
        print(f"결과: 실패 {len(_failures)}개")
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-4 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
