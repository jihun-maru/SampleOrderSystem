"""
Phase F-1 검증 스크립트 — 메인 메뉴 (R-2)
실행: python tests/test_f1_main_menu.py  (프로젝트 루트에서)

PRD 요구사항:
  R-2-1  기능별 선택 화면 — 5개 메뉴 항목 표시
  R-2-2  전체 시료 요약 정보 표시
  R-2-3  5개 메뉴 항목 연결 (시료관리/주문/모니터링/출고/생산)
"""
import ast
import io
import os
import sys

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


# ──────────────────────────────────────────────
# F1-1  파일 구조
# ──────────────────────────────────────────────
def test_files_exist():
    print("\n[F1-1] 파일 구조 확인")
    for path in ["view/main_menu_view.py", "main.py"]:
        check(os.path.isfile(path), f"파일 존재: {path}")


# ──────────────────────────────────────────────
# F1-2  MainMenuView 클래스 및 메서드 존재
# ──────────────────────────────────────────────
def test_main_menu_view_methods():
    print("\n[F1-2] MainMenuView 메서드 존재")
    try:
        from view.main_menu_view import MainMenuView
        view = MainMenuView()
        for method in ("display_menu", "display_summary", "get_menu_choice"):
            check(callable(getattr(view, method, None)), f"MainMenuView.{method}() 존재")
    except Exception as e:
        check(False, f"MainMenuView import 실패: {e}")


# ──────────────────────────────────────────────
# F1-3  display_menu() — 5개 메뉴 항목 출력 (R-2-1, R-2-3)
# ──────────────────────────────────────────────
def test_display_menu_has_five_items():
    print("\n[F1-3] display_menu() — 5개 메뉴 항목 출력 확인")
    try:
        from view.main_menu_view import MainMenuView
        buf = io.StringIO()
        sys.stdout = buf
        MainMenuView().display_menu()
        sys.stdout = sys.__stdout__
        output = buf.getvalue()

        # 1~5 번호가 모두 포함되어야 함
        for n in ("1", "2", "3", "4", "5"):
            check(n in output, f"메뉴 번호 '{n}' 출력 포함")

        # 핵심 기능명 포함 확인
        keywords = ["시료", "주문", "모니터", "출고", "생산"]
        for kw in keywords:
            check(kw in output, f"메뉴 키워드 '{kw}' 출력 포함")

        # 종료 옵션 존재 (0 또는 q)
        has_exit = ("0" in output) or ("q" in output.lower())
        check(has_exit, "종료 옵션(0 또는 q) 포함")
    except Exception as e:
        sys.stdout = sys.__stdout__
        check(False, f"display_menu() 실행 중 예외: {e}")


# ──────────────────────────────────────────────
# F1-4  display_summary() — 시료 요약 정보 출력 (R-2-2)
# ──────────────────────────────────────────────
def test_display_summary():
    print("\n[F1-4] display_summary() — 시료 요약 정보 출력 확인")
    try:
        from model.sample import Sample
        from view.main_menu_view import MainMenuView

        s1 = Sample("S001", "GaN 웨이퍼", 2.5, 0.9)
        s1.add_stock(100)
        s2 = Sample("S002", "SiC 웨이퍼", 3.0, 0.85)
        s2.add_stock(50)

        buf = io.StringIO()
        sys.stdout = buf
        MainMenuView().display_summary([s1, s2])
        sys.stdout = sys.__stdout__
        output = buf.getvalue()

        check("2" in output, "display_summary(): 시료 수(2) 출력 포함")
        check("150" in output, "display_summary(): 총 재고(150) 출력 포함")
    except Exception as e:
        sys.stdout = sys.__stdout__
        check(False, f"display_summary() 실행 중 예외: {e}")


def test_display_summary_empty():
    print("\n[F1-4b] display_summary() — 빈 목록 처리")
    try:
        from view.main_menu_view import MainMenuView
        buf = io.StringIO()
        sys.stdout = buf
        MainMenuView().display_summary([])
        sys.stdout = sys.__stdout__
        output = buf.getvalue()
        check(len(output.strip()) > 0, "display_summary([]): 빈 목록에도 출력 있음")
    except Exception as e:
        sys.stdout = sys.__stdout__
        check(False, f"display_summary([]) 예외: {e}")


# ──────────────────────────────────────────────
# F1-5  AST — main_menu_view.py 역할 경계
# ──────────────────────────────────────────────
def test_ast_role_boundary():
    print("\n[F1-5] AST — main_menu_view.py 역할 경계")
    path = "view/main_menu_view.py"
    try:
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src)

        # controller 모듈 import 금지
        imports = [
            n for n in ast.walk(tree)
            if isinstance(n, (ast.Import, ast.ImportFrom))
        ]
        for node in imports:
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            for name in names:
                if name and "controller" in name.lower():
                    check(False, f"main_menu_view.py — controller import 금지 위반: {name}")
                    return
        check(True, "main_menu_view.py — controller import 없음")

        # math 모듈 import 금지
        for node in imports:
            names = (
                [a.name for a in node.names]
                if isinstance(node, ast.Import)
                else [node.module or ""]
            )
            for name in names:
                if name == "math":
                    check(False, "main_menu_view.py — math import 금지 위반")
                    return
        check(True, "main_menu_view.py — math import 없음")
    except Exception as e:
        check(False, f"AST 분석 실패: {e}")


# ──────────────────────────────────────────────
# F1-6  main.py — 5개 메뉴 분기 존재 (AST)
# ──────────────────────────────────────────────
def test_main_py_has_menu_branches():
    print("\n[F1-6] main.py — 5개 메뉴 분기 존재 확인")
    try:
        src = open("main.py", encoding="utf-8").read()
        # 각 메뉴 번호가 조건 분기로 등장하는지 확인
        for num in ("1", "2", "3", "4", "5"):
            check(
                f'"{num}"' in src or f"'{num}'" in src,
                f"main.py — 메뉴 '{num}' 분기 코드 존재",
            )
    except Exception as e:
        check(False, f"main.py 읽기 실패: {e}")


# ══════════════════════════════════════════════
def main():
    print("=" * 54)
    print("  Phase F-1 검증 — 메인 메뉴 (R-2)")
    print("=" * 54)

    test_files_exist()
    test_main_menu_view_methods()
    test_display_menu_has_five_items()
    test_display_summary()
    test_display_summary_empty()
    test_ast_role_boundary()
    test_main_py_has_menu_branches()

    print("\n" + "-" * 54)
    total = len(_failures)
    passed = (
        sum(1 for line in open(__file__, encoding="utf-8").read().splitlines()
            if line.strip().startswith("check("))
        - total
    )
    print(f"결과: {54 - total}개 확인 중 실패 {total}개")
    if _failures:
        print("실패 항목:")
        for f in _failures:
            print(f"  - {f}")
        sys.exit(1)
    else:
        print("✓ Phase F-1 검증 완료 — 모든 항목 통과")


if __name__ == "__main__":
    main()
