"""
Phase F-6 검증 스크립트 — 출고 처리 (R-7)
실행: python tests/test_f6_shipping.py  (프로젝트 루트에서)

PRD 요구사항:
  R-7-1  CONFIRMED 상태 주문에 대해 출고 실행 (목록 표시 후 선택)
  R-7-2  출고 처리 시 주문 상태 → RELEASE, 즉시 저장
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
    from controller.order_controller import OrderController
    from controller.sample_controller import SampleController
    from controller.shipping_controller import ShippingController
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
    shc = ShippingController(o_repo)
    return sc, oc, shc, s_repo, o_repo


# ──────────────────────────────────────────────
# F6-1  CONFIRMED 목록 조회 — CONFIRMED만 반환 (R-7-1)
# ──────────────────────────────────────────────
def test_list_confirmed_orders():
    print("\n[F6-1] CONFIRMED 목록 조회 — CONFIRMED만 반환")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, shc, s_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(100)
        s_repo.save(sample)

        # RESERVED 1개, CONFIRMED 2개 생성
        o_res = oc.place_order("S001", "A연구소", 5)  # RESERVED
        o_c1  = oc.place_order("S001", "B팹리스", 10)
        o_c2  = oc.place_order("S001", "C대학교", 15)
        oc.approve_order(o_c1.order_id)  # → CONFIRMED
        oc.approve_order(o_c2.order_id)  # → CONFIRMED

        confirmed = shc.list_confirmed_orders()
        check(len(confirmed) == 2, "list_confirmed_orders(): CONFIRMED 2개 반환")

        ids = {o.order_id for o in confirmed}
        check(o_c1.order_id in ids, "list_confirmed_orders(): o_c1 포함")
        check(o_c2.order_id in ids, "list_confirmed_orders(): o_c2 포함")
        check(o_res.order_id not in ids, "list_confirmed_orders(): RESERVED 주문 제외")


def test_list_confirmed_empty():
    print("\n[F6-1b] CONFIRMED 없을 때 빈 목록 반환")
    with tempfile.TemporaryDirectory() as tmp:
        _, _, shc, *_ = _setup(tmp)
        check(len(shc.list_confirmed_orders()) == 0,
              "list_confirmed_orders(): 빈 목록 반환")


# ──────────────────────────────────────────────
# F6-2  출고 처리 → RELEASE 전환 (R-7-2)
# ──────────────────────────────────────────────
def test_ship_order_release():
    print("\n[F6-2] 출고 처리 → RELEASE 전환")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, shc, s_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        oc.approve_order(order.order_id)  # → CONFIRMED

        shipped = shc.ship_order(order.order_id)
        check(shipped.status == OrderStatus.RELEASE, "ship_order(): RELEASE 전환")


# ──────────────────────────────────────────────
# F6-3  CONFIRMED 아닌 주문 출고 → ValueError (R-7-1)
# ──────────────────────────────────────────────
def test_ship_non_confirmed_raises():
    print("\n[F6-3] CONFIRMED 아닌 주문 출고 → ValueError")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, shc, *_ = _setup(tmp)

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        order = oc.place_order("S001", "A연구소", 10)  # RESERVED

        try:
            shc.ship_order(order.order_id)
            check(False, "RESERVED 주문 출고 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "RESERVED 주문 출고 시 ValueError 발생")
        except Exception as e:
            check(False, f"예상치 못한 예외: {e}")


# ──────────────────────────────────────────────
# F6-4  없는 주문 ID 출고 → ValueError
# ──────────────────────────────────────────────
def test_ship_nonexistent_order_raises():
    print("\n[F6-4] 없는 주문 ID 출고 → ValueError")
    with tempfile.TemporaryDirectory() as tmp:
        _, _, shc, *_ = _setup(tmp)
        try:
            shc.ship_order("NOT_EXIST")
            check(False, "없는 주문ID 출고 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "없는 주문ID 출고 시 ValueError 발생")
        except Exception as e:
            check(False, f"예상치 못한 예외: {e}")


# ──────────────────────────────────────────────
# F6-5  출고 후 Repository 즉시 저장 (R-7-2)
# ──────────────────────────────────────────────
def test_ship_order_persisted():
    print("\n[F6-5] 출고 후 Repository 즉시 저장")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, shc, s_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus
        from persistence.order_repository import OrderRepository

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        oc.approve_order(order.order_id)
        shc.ship_order(order.order_id)

        # 새 Repository 인스턴스로 다시 로드
        o_repo2 = OrderRepository(os.path.join(tmp, "orders.json"))
        saved = o_repo2.find_by_id(order.order_id)
        check(saved is not None, "출고 후 주문이 파일에 저장됨")
        check(saved.status == OrderStatus.RELEASE, "저장된 주문 상태 = RELEASE")


# ──────────────────────────────────────────────
# F6-6  ShippingView 메서드 존재 (R-7-1)
# ──────────────────────────────────────────────
def test_shipping_view_methods():
    print("\n[F6-6] ShippingView 메서드 존재")
    try:
        from view.shipping_view import ShippingView
        view = ShippingView()
        for m in ("display_confirmed_orders", "get_ship_choice", "display_ship_result"):
            check(callable(getattr(view, m, None)), f"ShippingView.{m}() 존재")
    except Exception as e:
        check(False, f"ShippingView import 실패: {e}")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-6 검증 — 출고 처리 (R-7)")
    print("=" * 54)

    test_list_confirmed_orders()
    test_list_confirmed_empty()
    test_ship_order_release()
    test_ship_non_confirmed_raises()
    test_ship_nonexistent_order_raises()
    test_ship_order_persisted()
    test_shipping_view_methods()

    print("\n" + "-" * 54)
    if _failures:
        print(f"결과: 실패 {len(_failures)}개")
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-6 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
