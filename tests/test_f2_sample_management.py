"""
Phase F-2 검증 스크립트 — 시료 관리 (R-3)
실행: python tests/test_f2_sample_management.py  (프로젝트 루트에서)

PRD 요구사항:
  R-3-1  시료 등록: 시료ID / 이름 / 평균생산시간 / 수율 (유효성 검사 포함)
  R-3-2  수율 정의: 0 < yield_rate ≤ 1
  R-3-3  시료 목록 조회: 재고 수량 포함
  R-3-4  시료 검색: 이름으로 검색
"""
import ast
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


def _make_controller(tmp: str):
    from controller.sample_controller import SampleController
    from persistence.sample_repository import SampleRepository
    repo = SampleRepository(os.path.join(tmp, "samples.json"))
    return SampleController(repo)


# ──────────────────────────────────────────────
# F2-1  시료 등록 정상 동작 (R-3-1)
# ──────────────────────────────────────────────
def test_register_sample_basic():
    print("\n[F2-1] 시료 등록 정상 동작")
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        try:
            s = sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
            check(s is not None, "register_sample(): Sample 객체 반환")
            check(s.sample_id == "S001", "register_sample(): sample_id 일치")
            check(s.name == "GaN 웨이퍼", "register_sample(): name 일치")
            check(s.avg_production_time == 2.5, "register_sample(): avg_production_time 일치")
            check(s.yield_rate == 0.9, "register_sample(): yield_rate 일치")
            check(hasattr(s, "stock"), "Sample 객체에 stock 속성 존재")
        except Exception as e:
            check(False, f"register_sample() 예외: {e}")


# ──────────────────────────────────────────────
# F2-2  중복 시료 ID 거부 (R-3-1)
# ──────────────────────────────────────────────
def test_register_duplicate_id():
    print("\n[F2-2] 중복 시료 ID 거부")
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        try:
            sc.register_sample("S001", "다른 이름", 1.0, 0.8)
            check(False, "중복 ID 등록 시 ValueError 미발생 — 누락")
        except ValueError:
            check(True, "중복 ID 등록 시 ValueError 발생")
        except Exception as e:
            check(False, f"중복 ID 등록 시 예상치 못한 예외: {e}")


# ──────────────────────────────────────────────
# F2-3  수율 범위 유효성 검사 (R-3-2)
# ──────────────────────────────────────────────
def test_yield_rate_validation():
    print("\n[F2-3] 수율 범위 유효성 검사 (0 < yield_rate ≤ 1)")
    invalid_rates = [0.0, -0.1, 1.1, 2.0]
    for rate in invalid_rates:
        with tempfile.TemporaryDirectory() as tmp:
            sc = _make_controller(tmp)
            try:
                sc.register_sample(f"S_YR_{rate}", "테스트", 1.0, rate)
                check(False, f"yield_rate={rate} 시 ValueError 미발생 — 누락")
            except ValueError:
                check(True, f"yield_rate={rate} 시 ValueError 발생")
            except Exception as e:
                check(False, f"yield_rate={rate} 예상치 못한 예외: {e}")

    # 경계값: yield_rate=1.0 은 허용
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        try:
            sc.register_sample("S_YR_1", "테스트", 1.0, 1.0)
            check(True, "yield_rate=1.0 (경계값) 허용")
        except ValueError:
            check(False, "yield_rate=1.0 (경계값) 불필요한 ValueError 발생")

    # 최소 유효값: 0.01
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        try:
            sc.register_sample("S_YR_001", "테스트", 1.0, 0.01)
            check(True, "yield_rate=0.01 (양수 최소) 허용")
        except ValueError:
            check(False, "yield_rate=0.01 (양수 최소) 불필요한 ValueError 발생")


# ──────────────────────────────────────────────
# F2-4  시료 목록 조회 — 재고 수량 포함 (R-3-3)
# ──────────────────────────────────────────────
def test_list_samples_includes_stock():
    print("\n[F2-4] 시료 목록 조회 — 재고 수량 포함")
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        s = sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        s.add_stock(30)

        samples = sc.list_samples()
        check(len(samples) == 1, "list_samples(): 1개 반환")
        check(hasattr(samples[0], "stock"), "list_samples(): 반환 Sample에 stock 속성 존재")


# ──────────────────────────────────────────────
# F2-5  시료 검색 — 이름 부분 일치 (R-3-4)
# ──────────────────────────────────────────────
def test_search_sample_by_name():
    print("\n[F2-5] 시료 검색 — 이름 부분 일치")
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        sc.register_sample("S002", "SiC 웨이퍼", 3.0, 0.85)
        sc.register_sample("S003", "InP 기판", 4.0, 0.80)

        results = sc.search_sample("웨이퍼")
        check(len(results) == 2, "search_sample('웨이퍼'): 2개 반환")

        results2 = sc.search_sample("GaN")
        check(len(results2) == 1, "search_sample('GaN'): 1개 반환")

        results3 = sc.search_sample("없는이름")
        check(len(results3) == 0, "search_sample('없는이름'): 빈 리스트 반환")


# ──────────────────────────────────────────────
# F2-6  시료 검색 — ID로도 검색 가능 여부 확인
# ──────────────────────────────────────────────
def test_search_or_get_by_id():
    print("\n[F2-6] ID 기반 조회 (get_sample)")
    with tempfile.TemporaryDirectory() as tmp:
        sc = _make_controller(tmp)
        sc.register_sample("S001", "GaN 웨이퍼", 2.5, 0.9)

        s = sc.get_sample("S001")
        check(s is not None, "get_sample('S001'): Sample 반환")
        check(s.sample_id == "S001", "get_sample(): sample_id 일치")

        none_result = sc.get_sample("NOTEXIST")
        check(none_result is None, "get_sample('NOTEXIST'): None 반환")


# ──────────────────────────────────────────────
# F2-7  SampleView 메서드 존재 (R-3-3, R-3-4)
# ──────────────────────────────────────────────
def test_sample_view_methods():
    print("\n[F2-7] SampleView 메서드 존재 확인")
    try:
        from view.sample_view import SampleView
        view = SampleView()
        methods = [
            "display_sample_menu",
            "display_sample_list",
            "get_search_keyword",
            "display_search_result",
        ]
        for m in methods:
            check(callable(getattr(view, m, None)), f"SampleView.{m}() 존재")
    except Exception as e:
        check(False, f"SampleView import 실패: {e}")


# ──────────────────────────────────────────────
# F2-8  AST — sample_view.py 역할 경계
# ──────────────────────────────────────────────
def test_ast_sample_view():
    print("\n[F2-8] AST — sample_view.py 역할 경계")
    path = "view/sample_view.py"
    try:
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src)

        # math import 금지
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    check(alias.name != "math", "sample_view.py — math import 금지")
            elif isinstance(node, ast.ImportFrom):
                if node.module == "math":
                    check(False, "sample_view.py — math import 금지 위반")
                    return
        check(True, "sample_view.py — math import 없음")

        # open() 파일 I/O 금지
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id == "open":
                    check(False, "sample_view.py — open() 직접 호출 금지 위반")
                    return
        check(True, "sample_view.py — open() 직접 호출 없음")
    except Exception as e:
        check(False, f"AST 분석 실패: {e}")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-2 검증 — 시료 관리 (R-3)")
    print("=" * 54)

    test_register_sample_basic()
    test_register_duplicate_id()
    test_yield_rate_validation()
    test_list_samples_includes_stock()
    test_search_sample_by_name()
    test_search_or_get_by_id()
    test_sample_view_methods()
    test_ast_sample_view()

    print("\n" + "-" * 54)
    if _failures:
        print(f"결과: 실패 {len(_failures)}개")
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-2 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
