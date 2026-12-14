#!/usr/bin/env python3
"""Повний розрахунок та незалежна верифікація Завдання 1 (Варіант 14, метод Якобі)."""
import json
import sys
from fractions import Fraction
from pathlib import Path
import numpy as np

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from tasks.task01_code import check_diagonal_dominance, build_jacobi_system, jacobi_solve

N = 14
A = [
    [48, -1, -11, -7, 16],
    [13, 81, -20, 5, -7],
    [5, 6, 52, -3, -11],
    [-1, -19, -13, 45, -4],
    [-8, 4, -3, 4, -50],
]
b = [4 * N, -2 * N, -9 * N, -4 * N, 15 * N]  # [56, -28, -126, -56, 210]


def exact_gauss_fraction(A_in, b_in):
    """Незалежний точний розв'язувач методом Гауса у Fraction для 100% перевірки."""
    n = len(A_in)
    M = [[Fraction(A_in[i][j]) for j in range(n)] + [Fraction(b_in[i])] for i in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if M[r][col] != 0)
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= pv
        for r in range(n):
            if r != col and M[r][col] != 0:
                f = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


def main():
    ok_dom, norm_inf = check_diagonal_dominance(A)
    assert ok_dom, "Матриця не має суворого діагонального переважання!"
    B, c = build_jacobi_system(A, b)
    x_jac, history, frac_history = jacobi_solve(A, b, eps=1e-6, max_iter=100, exact_frac_iters=3)

    # Незалежна перевірка 1: точний розв'язок у Fraction
    x_exact = exact_gauss_fraction(A, b)
    # Незалежна перевірка 2: numpy.linalg.solve
    x_np = np.linalg.solve(np.array(A, dtype=float), np.array(b, dtype=float))

    # Перевірка нев'язки A*x - b
    residuals = [
        sum(A[i][j] * x_jac[j] for j in range(5)) - b[i]
        for i in range(5)
    ]
    max_res = max(abs(r) for r in residuals)
    max_err_vs_exact = max(abs(x_jac[i] - float(x_exact[i])) for i in range(5))
    max_err_vs_np = max(abs(x_jac[i] - float(x_np[i])) for i in range(5))

    assert max_res < 1e-4, f"Завелика нев'язка: {max_res}"
    assert max_err_vs_exact < 1e-5, f"Розбіжність із точним розв'язком: {max_err_vs_exact}"
    assert max_err_vs_np < 1e-5, f"Розбіжність із numpy: {max_err_vs_np}"

    # Також перевіримо, що для кожної точної ітерації формула збігається з B*x + c
    x_check = [Fraction(0)] * 5
    for k, x_f, d_f in frac_history:
        x_next = [c[i] + sum(B[i][j] * x_check[j] for j in range(5)) for i in range(5)]
        assert x_next == x_f
        assert max(abs(x_next[i] - x_check[i]) for i in range(5)) == d_f
        x_check = x_next

    print(f"=== TASK 1 VERIFICATION (N={N}, b={b}) ===")
    print(f"Diagonal dominance: {ok_dom}, ||B||_inf = {norm_inf} ({float(norm_inf):.6f})")
    print(f"Total iterations (eps=1e-6): {len(history)}")
    print("\nExact fractional iterations:")
    for k, xf, df in frac_history:
        print(f"  k={k}: diff={df} ({float(df):.6f})")
        for i, v in enumerate(xf, 1):
            print(f"    x{i}^({k}) = {v}  ({float(v):.6f})")
    print("\nFinal Jacobi solution vs Exact:")
    for i in range(5):
        print(f"  x{i+1}: jacobi={x_jac[i]:.6f}, exact={float(x_exact[i]):.6f}, diff={abs(x_jac[i]-float(x_exact[i])):.2e}")
    print(f"Max residual ||Ax - b||_inf = {max_res:.3e}")
    print("ALL TASK 1 CHECKS PASSED!")

    out_data = {
        "N": N,
        "A": A,
        "b": b,
        "norm_inf": [norm_inf.numerator, norm_inf.denominator],
        "B": [[[v.numerator, v.denominator] for v in row] for row in B],
        "c": [[v.numerator, v.denominator] for v in c],
        "frac_history": [
            {
                "k": k,
                "x": [[v.numerator, v.denominator] for v in xf],
                "x_float": [float(v) for v in xf],
                "diff": [df.numerator, df.denominator],
                "diff_float": float(df),
            }
            for k, xf, df in frac_history
        ],
        "history": [
            {"k": k, "x": xv, "diff": d}
            for k, xv, d in history
        ],
        "x_exact_float": [float(v) for v in x_exact],
        "residuals": residuals,
        "max_residual": max_res,
    }
    out_file = WORK_DIR / "out/sections/task01.json"
    out_file.write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
