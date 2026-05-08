"""
Phase F-5 검증 스크립트 — 모니터링 (R-6)
실행: python tests/test_f5_monitoring.py  (프로젝트 루트에서)

PRD 요구사항:
  R-6-1  상태별 주문 수: RESERVED/PRODUCING/CONFIRMED/RELEASE — REJECTED 제외
  R-6-2  시료별 재고 수량 표시
  R-6-3  여유: 재고 ≥ CONFIRMED + PRODUCING 주문 수량 합계
  R-6-4  부족: 0 < 재고 < 활성 주문 합계
  R-6-5  고갈: 재고 = 0
"""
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


def _setup(tmp: str):
    from controller.monitoring_controller import MonitoringController
    from controller.order_controller import OrderController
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
    mc = MonitoringController(o_repo, s_repo)
    return sc, oc, mc, s_repo, o_repo


# ──────────────────────────────────────────────
# F5-1  상태별 주문 수 — REJECTED 제외 (R-6-1)
# ──────────────────────────────────────────────
def test_orders_by_status_excludes_rejected():
    print("\n[F5-1] 상태별 주문 수 — REJECTED 제외 확인")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, mc, s_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        o1 = oc.place_order("S001", "A연구소", 5)   # RESERVED
        o2 = oc.place_order("S001", "B팹리스", 5)   # → REJECTED
        oc.reject_order(o2.order_id)

        result = mc.get_orders_by_status()

        # 반환 키가 OrderStatus enum 이거나 문자열일 수 있으므로 양쪽 확인
        def _get(status: OrderStatus) -> list:
            return result.get(status) or result.get(status.value) or []

        check(OrderStatus.REJECTED not in result and "REJECTED" not in result,
              "get_orders_by_status(): REJECTED 키 없음")
        check(len(_get(OrderStatus.RESERVED)) == 1,
              "get_orders_by_status(): RESERVED 1개")


# ──────────────────────────────────────────────
# F5-2  상태별 4개 키 반환 (R-6-1)
# ──────────────────────────────────────────────
def test_orders_by_status_four_keys():
    print("\n[F5-2] 상태별 주문 수 — 4개 상태 키 반환")
    with tempfile.TemporaryDirectory() as tmp:
        _, _, mc, *_ = _setup(tmp)
        from model.order_status import OrderStatus

        result = mc.get_orders_by_status()
        expected = {OrderStatus.RESERVED, OrderStatus.PRODUCING,
                    OrderStatus.CONFIRMED, OrderStatus.RELEASE}
        # enum 또는 문자열로 반환될 수 있음
        keys_as_enum = {k for k in result if isinstance(k, OrderStatus)}
        keys_as_str  = {k for k in result if isinstance(k, str)}
        has_all = (
            expected.issubset(keys_as_enum) or
            {s.value for s in expected}.issubset(keys_as_str)
        )
        check(has_all, "get_orders_by_status(): 4개 상태 키(RESERVED/PRODUCING/CONFIRMED/RELEASE) 포함")


# ──────────────────────────────────────────────
# F5-3  재고 = 0 → 고갈 (R-6-5)
# ──────────────────────────────────────────────
def test_stock_status_depleted():
    print("\n[F5-3] 재고 = 0 → 고갈")
    with tempfile.TemporaryDirectory() as tmp:
        sc, _, mc, *_ = _setup(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        # 재고 0 (기본값)

        result = mc.get_stock_status()
        check(len(result) == 1, "get_stock_status(): 1개 반환")
        label = result[0].get("label") or result[0].get("status", "")
        check(label == "고갈", f"재고=0 → label='고갈' (실제: '{label}')")


# ──────────────────────────────────────────────
# F5-4  재고 ≥ 활성 주문 합계 → 여유 (R-6-3)
# ──────────────────────────────────────────────
def test_stock_status_sufficient():
    print("\n[F5-4] 재고 ≥ 활성 주문 합계 → 여유")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, mc, s_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(100)
        s_repo.save(sample)

        # CONFIRMED 주문 10개 수동 생성 (재고 100 ≥ 10 → 여유)
        o = oc.place_order("S001", "A연구소", 10)
        sample2 = s_repo.find_by_id("S001")
        sample2.add_stock(0)  # 재고 그대로
        oc.approve_order(o.order_id)  # → CONFIRMED (재고 차감: 100→90)

        result = mc.get_stock_status()
        label = result[0].get("label") or result[0].get("status", "")
        check(label == "여유", f"재고(90) ≥ 활성주문(0) → '여유' (실제: '{label}')")


# ──────────────────────────────────────────────
# F5-5  0 < 재고 < 활성 주문 합계 → 부족 (R-6-4)
# ──────────────────────────────────────────────
def test_stock_status_shortage():
    print("\n[F5-5] 0 < 재고 < 활성 주문 합계 → 부족")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, mc, s_repo, o_repo = _setup(tmp)
        from model.order import Order
        from model.order_status import OrderStatus
        from persistence.order_repository import OrderRepository

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(5)  # 재고 5
        s_repo.save(sample)

        # CONFIRMED 주문 15개 직접 생성 (재고 5 < 15 → 부족)
        order = Order("O_TEST", "S001", "테스트", 15)
        order.transition_to(OrderStatus.CONFIRMED)
        o_repo.save(order)

        result = mc.get_stock_status()
        label = result[0].get("label") or result[0].get("status", "")
        check(label == "부족", f"재고(5) < 활성주문(15) → '부족' (실제: '{label}')")


# ──────────────────────────────────────────────
# F5-6  경계값: 재고 = 활성 주문 합계 → 여유 (R-6-3)
# ──────────────────────────────────────────────
def test_stock_status_boundary_sufficient():
    print("\n[F5-6] 경계값: 재고 = 활성 주문 합계 → 여유")
    with tempfile.TemporaryDirectory() as tmp:
        sc, _, mc, s_repo, o_repo = _setup(tmp)
        from model.order import Order
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(10)  # 재고 10
        s_repo.save(sample)

        order = Order("O_BOUND", "S001", "테스트", 10)
        order.transition_to(OrderStatus.CONFIRMED)
        o_repo.save(order)

        result = mc.get_stock_status()
        label = result[0].get("label") or result[0].get("status", "")
        check(label == "여유", f"재고(10) = 활성주문(10) → '여유' (실제: '{label}')")


# ──────────────────────────────────────────────
# F5-7  REJECTED 주문은 활성 주문 계산에서 제외
# ──────────────────────────────────────────────
def test_rejected_not_counted_in_active():
    print("\n[F5-7] REJECTED 주문은 활성 주문 계산에서 제외")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, mc, s_repo, _ = _setup(tmp)

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(5)  # 재고 5
        s_repo.save(sample)

        # 주문 100개지만 REJECTED → 활성 주문 0 → 여유
        o = oc.place_order("S001", "A연구소", 100)
        oc.reject_order(o.order_id)

        result = mc.get_stock_status()
        label = result[0].get("label") or result[0].get("status", "")
        check(label == "여유", f"REJECTED 주문만 있으면 재고(5) → '여유' (실제: '{label}')")


# ──────────────────────────────────────────────
# F5-8  MonitoringView 메서드 존재 (R-6-1, R-6-2)
# ──────────────────────────────────────────────
def test_monitoring_view_methods():
    print("\n[F5-8] MonitoringView 메서드 존재")
    try:
        from view.monitoring_view import MonitoringView
        view = MonitoringView()
        for m in ("display_orders_by_status", "display_stock_status"):
            check(callable(getattr(view, m, None)), f"MonitoringView.{m}() 존재")
    except Exception as e:
        check(False, f"MonitoringView import 실패: {e}")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-5 검증 — 모니터링 (R-6)")
    print("=" * 54)

    test_orders_by_status_excludes_rejected()
    test_orders_by_status_four_keys()
    test_stock_status_depleted()
    test_stock_status_sufficient()
    test_stock_status_shortage()
    test_stock_status_boundary_sufficient()
    test_rejected_not_counted_in_active()
    test_monitoring_view_methods()

    print("\n" + "-" * 54)
    if _failures:
        print(f"결과: 실패 {len(_failures)}개")
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-5 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
