"""
Phase F-3 검증 스크립트 — 주문 처리 (R-4, R-5)
실행: python tests/test_f3_order_processing.py  (프로젝트 루트에서)

PRD 요구사항:
  R-4-1  주문 생성: 시료ID + 고객명 + 수량 → RESERVED
  R-4-2  접수 시 주문 상태 = RESERVED
  R-5-1  RESERVED 목록 표시
  R-5-2  승인 + 재고 충분(stock >= quantity) → CONFIRMED + 재고 차감
  R-5-3  승인 + 재고 부족(stock < quantity) → PRODUCING + 생산 라인 등록
  R-5-4  거절 → REJECTED (재고 변경 없음)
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
    return sc, oc, s_repo, o_repo, line


# ──────────────────────────────────────────────
# F3-1  주문 접수 — RESERVED 상태 (R-4-1, R-4-2)
# ──────────────────────────────────────────────
def test_place_order_reserved():
    print("\n[F3-1] 주문 접수 — RESERVED 상태 생성")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, *_ = _setup(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        from model.order_status import OrderStatus
        order = oc.place_order("S001", "A연구소", 10)
        check(order is not None, "place_order(): Order 객체 반환")
        check(order.status == OrderStatus.RESERVED, "place_order(): 상태 = RESERVED")
        check(order.sample_id == "S001", "place_order(): sample_id 일치")
        check(order.customer == "A연구소", "place_order(): customer 일치")
        check(order.quantity == 10, "place_order(): quantity 일치")


# ──────────────────────────────────────────────
# F3-2  없는 시료 ID → ValueError (R-4-1)
# ──────────────────────────────────────────────
def test_place_order_invalid_sample():
    print("\n[F3-2] 없는 시료 ID → ValueError")
    with tempfile.TemporaryDirectory() as tmp:
        _, oc, *_ = _setup(tmp)
        try:
            oc.place_order("NOT_EXIST", "고객", 5)
            check(False, "없는 시료ID 주문 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "없는 시료ID 주문 시 ValueError 발생")
        except Exception as e:
            check(False, f"예상치 못한 예외: {e}")


# ──────────────────────────────────────────────
# F3-3  RESERVED 목록 조회 (R-5-1)
# ──────────────────────────────────────────────
def test_list_reserved_orders():
    print("\n[F3-3] RESERVED 목록 조회")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, *_ = _setup(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)

        # 주문 없을 때 빈 목록
        check(len(oc.list_reserved_orders()) == 0, "list_reserved_orders(): 초기 빈 목록")

        oc.place_order("S001", "A연구소", 5)
        oc.place_order("S001", "B팹리스", 3)
        reserved = oc.list_reserved_orders()
        check(len(reserved) == 2, "list_reserved_orders(): 2개 반환")


# ──────────────────────────────────────────────
# F3-4  승인 — 재고 충분 → CONFIRMED + 재고 차감 (R-5-2)
# ──────────────────────────────────────────────
def test_approve_order_sufficient_stock():
    print("\n[F3-4] 승인 — 재고 충분 → CONFIRMED + 재고 차감")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, s_repo, *_ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        approved = oc.approve_order(order.order_id)

        check(approved.status == OrderStatus.CONFIRMED, "재고 충분 승인 → CONFIRMED")

        updated_sample = s_repo.find_by_id("S001")
        check(updated_sample.stock == 40, "재고 충분 승인 → 재고 차감 (50-10=40)")


# ──────────────────────────────────────────────
# F3-5  승인 — 재고 부족 → PRODUCING + 생산 라인 등록 (R-5-3)
# ──────────────────────────────────────────────
def test_approve_order_insufficient_stock():
    print("\n[F3-5] 승인 — 재고 부족 → PRODUCING + 생산 라인 등록")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, s_repo, _, line = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        # 재고 5, 주문 20 → 부족

        order = oc.place_order("S001", "A연구소", 20)
        approved = oc.approve_order(order.order_id)

        check(approved.status == OrderStatus.PRODUCING, "재고 부족 승인 → PRODUCING")
        check(line.current_job is not None, "재고 부족 승인 → 생산 라인에 작업 등록")
        check(
            line.current_job.order.order_id == order.order_id,
            "생산 라인 current_job의 order_id 일치",
        )


# ──────────────────────────────────────────────
# F3-6  거절 → REJECTED (재고 변경 없음) (R-5-4)
# ──────────────────────────────────────────────
def test_reject_order():
    print("\n[F3-6] 거절 → REJECTED (재고 변경 없음)")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, s_repo, *_ = _setup(tmp)
        from model.order_status import OrderStatus

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        rejected = oc.reject_order(order.order_id)

        check(rejected.status == OrderStatus.REJECTED, "거절 → REJECTED")

        updated_sample = s_repo.find_by_id("S001")
        check(updated_sample.stock == 50, "거절 후 재고 변경 없음 (50 유지)")


# ──────────────────────────────────────────────
# F3-7  RESERVED 아닌 주문 승인/거절 → ValueError
# ──────────────────────────────────────────────
def test_approve_non_reserved_raises():
    print("\n[F3-7] RESERVED 아닌 주문 승인/거절 → ValueError")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, s_repo, *_ = _setup(tmp)

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        oc.approve_order(order.order_id)  # → CONFIRMED

        try:
            oc.approve_order(order.order_id)  # 이미 CONFIRMED
            check(False, "CONFIRMED 주문 재승인 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "CONFIRMED 주문 재승인 시 ValueError 발생")

        try:
            oc.reject_order(order.order_id)  # 이미 CONFIRMED
            check(False, "CONFIRMED 주문 거절 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "CONFIRMED 주문 거절 시 ValueError 발생")


# ──────────────────────────────────────────────
# F3-8  승인 후 Repository 저장 확인
# ──────────────────────────────────────────────
def test_approve_persisted():
    print("\n[F3-8] 승인 후 Repository 저장 확인")
    with tempfile.TemporaryDirectory() as tmp:
        sc, oc, s_repo, o_repo, _ = _setup(tmp)
        from model.order_status import OrderStatus
        from persistence.order_repository import OrderRepository

        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sample = s_repo.find_by_id("S001")
        sample.add_stock(50)
        s_repo.save(sample)

        order = oc.place_order("S001", "A연구소", 10)
        oc.approve_order(order.order_id)

        # 새 Repository 인스턴스로 다시 로드
        o_repo2 = OrderRepository(os.path.join(tmp, "orders.json"))
        saved_order = o_repo2.find_by_id(order.order_id)
        check(saved_order is not None, "승인 후 주문이 파일에 저장됨")
        check(saved_order.status == OrderStatus.CONFIRMED, "저장된 주문 상태 = CONFIRMED")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-3 검증 — 주문 처리 (R-4, R-5)")
    print("=" * 54)

    test_place_order_reserved()
    test_place_order_invalid_sample()
    test_list_reserved_orders()
    test_approve_order_sufficient_stock()
    test_approve_order_insufficient_stock()
    test_reject_order()
    test_approve_non_reserved_raises()
    test_approve_persisted()

    print("\n" + "-" * 54)
    if _failures:
        print(f"결과: 실패 {len(_failures)}개")
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-3 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
