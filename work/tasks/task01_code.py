from fractions import Fraction


# Перевірка діагонального переважання та обчислення норми ||B||_inf
def check_diagonal_dominance(A):
    max_row_norm = Fraction(0)
    for i, row in enumerate(A):
        diag = abs(Fraction(row[i]))
        if diag == 0:
            return False, None
        off_diag_sum = sum(abs(Fraction(row[j])) for j in range(len(row)) if j != i)
        row_norm = off_diag_sum / diag
        if row_norm > max_row_norm:
            max_row_norm = row_norm
        if diag <= off_diag_sum:
            return False, max_row_norm
    return True, max_row_norm


# Приведення A*x = b до вигляду x = B*x + c у дробах
def build_jacobi_system(A, b):
    n = len(A)
    B = [[Fraction(0) for _ in range(n)] for _ in range(n)]
    c = [Fraction(0) for _ in range(n)]
    for i in range(n):
        diag = Fraction(A[i][i])
        c[i] = Fraction(b[i]) / diag
        for j in range(n):
            if i != j:
                B[i][j] = -Fraction(A[i][j]) / diag
    return B, c


# Розв'язання СЛАР методом Якобі (простої ітерації)
def jacobi_solve(A, b, eps=1e-6, max_iter=100, exact_frac_iters=3):
    n = len(A)
    B, c = build_jacobi_system(A, b)

    # Початкове наближення x^(0) = (0, 0, ..., 0)
    x_prev_frac = [Fraction(0) for _ in range(n)]
    frac_history = []
    history = []

    x_prev = [0.0] * n
    B_float = [[float(v) for v in row] for row in B]
    c_float = [float(v) for v in c]

    for k in range(1, max_iter + 1):
        if k <= exact_frac_iters:
            # Точне обчислення перших ітерацій у звичайних дробах
            x_curr_frac = [
                c[i] + sum(B[i][j] * x_prev_frac[j] for j in range(n))
                for i in range(n)
            ]
            diff_frac = max(abs(x_curr_frac[i] - x_prev_frac[i]) for i in range(n))
            frac_history.append((k, x_curr_frac, diff_frac))
            x_prev_frac = x_curr_frac
            x_curr = [float(v) for v in x_curr_frac]
            diff = float(diff_frac)
        else:
            # Наступне наближення: x_i^(k) = c_i + sum(B_ij * x_j^(k-1))
            x_curr = [
                c_float[i] + sum(B_float[i][j] * x_prev[j] for j in range(n))
                for i in range(n)
            ]
            diff = max(abs(x_curr[i] - x_prev[i]) for i in range(n))

        history.append((k, x_curr, diff))
        x_prev = x_curr

        if diff < eps:
            break

    return x_prev, history, frac_history
