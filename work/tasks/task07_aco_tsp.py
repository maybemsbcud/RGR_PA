#!/usr/bin/env python3
"""Завдання 7 (Варіант 14):
Мурашиний алгоритм (ACO) для задачі комівояжера (1 ітерація, M = 3 мурахи).
Формули строго за слайдами 50-52, 60-61 лекції л56.
"""
import itertools
import json
from pathlib import Path

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")

N_VAR = 14
D = [
    [0, 12, 13, 11, 3],
    [6, 0, 18, 6, N_VAR],
    [11, 4, 0, 10, 15],
    [14, N_VAR, 19, 0, 19],
    [5, 19, 8, 10, 0],
]

TAU = [
    [0.0, 0.87, 0.68, 0.55, 0.44],
    [0.86, 0.0, 0.32, 0.93, 0.29],
    [0.61, 0.81, 0.0, 0.65, 0.34],
    [0.70, 0.43, 0.61, 0.0, 0.80],
    [0.28, 0.27, 0.48, 0.49, 0.0],
]

ALPHA = 0.86
BETA = 0.46
RHO = 0.89
START_CITY = 1  # 1-індексована вершина
L_MIN = 24

ANT_PRNG = [
    [0.975, 0.011, 0.546],
    [0.831, 0.124, 0.423],
    [0.102, 0.983, 0.321],
]


def solve_exact_tsp():
    best_len = None
    best_tour = None
    for perm in itertools.permutations([2, 3, 4, 5]):
        tour = [1, *perm, 1]
        length = sum(D[tour[i] - 1][tour[i + 1] - 1] for i in range(5))
        if best_len is None or length < best_len:
            best_len = length
            best_tour = tour
    return best_len, best_tour


def main():
    n = 5
    exact_len, exact_tour = solve_exact_tsp()

    # Матриця видимості eta_ij = 1 / d_ij
    eta = [[0.0 if i == j else 1.0 / D[i][j] for j in range(n)] for i in range(n)]

    ants_data = []
    delta_total = [[0.0] * n for _ in range(n)]

    for ant_idx, r_list in enumerate(ANT_PRNG, 1):
        cur = START_CITY
        visited = [cur]
        unvisited = [c for c in range(1, n + 1) if c != cur]
        steps = []

        for step_num, r_val in enumerate(r_list, 1):
            # Обчислюємо чисельники w_j = tau_{i,j}^alpha * eta_{i,j}^beta
            weights = []
            for j in unvisited:
                t_ij = TAU[cur - 1][j - 1]
                e_ij = eta[cur - 1][j - 1]
                w_ij = (t_ij ** ALPHA) * (e_ij ** BETA)
                weights.append((j, t_ij, D[cur - 1][j - 1], e_ij, w_ij))
            sum_w = sum(x[4] for x in weights)
            probs = []
            cdf = 0.0
            chosen = None
            for j, t_ij, d_ij, e_ij, w_ij in weights:
                p_ij = w_ij / sum_w
                cdf += p_ij
                if chosen is None and r_val <= cdf + 1e-12:
                    chosen = j
                probs.append({
                    "to": j,
                    "d": d_ij,
                    "tau": t_ij,
                    "eta": e_ij,
                    "weight": w_ij,
                    "prob": p_ij,
                    "cdf": cdf,
                })
            assert abs(cdf - 1.0) < 1e-9, f"Сума ймовірностей != 1: {cdf}"
            assert chosen is not None
            steps.append({
                "step": step_num,
                "from": cur,
                "r": r_val,
                "sum_w": sum_w,
                "candidates": probs,
                "chosen": chosen,
            })
            cur = chosen
            visited.append(cur)
            unvisited.remove(cur)

        # Залишилась 1 невідвідана вершина, перехід у неї та повернення у старт
        assert len(unvisited) == 1
        last_city = unvisited[0]
        visited.append(last_city)
        visited.append(START_CITY)

        # Перевірка гамільтонового циклу
        assert len(visited) == 6
        assert visited[0] == START_CITY and visited[-1] == START_CITY
        assert sorted(visited[:-1]) == [1, 2, 3, 4, 5]

        edges = [(visited[i], visited[i + 1]) for i in range(5)]
        edge_lens = [D[u - 1][v - 1] for u, v in edges]
        tour_len = sum(edge_lens)
        assert tour_len >= exact_len
        delta_k = L_MIN / tour_len
        for u, v in edges:
            delta_total[u - 1][v - 1] += delta_k

        ants_data.append({
            "ant": ant_idx,
            "steps": steps,
            "forced_last": last_city,
            "tour": visited,
            "edges": [list(e) for e in edges],
            "edge_lens": edge_lens,
            "length": tour_len,
            "delta_tau": delta_k,
        })

    # Оновлена матриця феромонів: tau'_ij = (1 - rho) * tau_ij + sum_k delta_tau_{ij,k}
    tau_new = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j:
                tau_new[i][j] = 0.0
            else:
                tau_new[i][j] = (1.0 - RHO) * TAU[i][j] + delta_total[i][j]
                assert tau_new[i][j] >= 0.0

    # Незалежна перевірка суми феромону в матриці
    expected_total_tau = (1.0 - RHO) * sum(sum(r) for r in TAU) + sum(5 * a["delta_tau"] for a in ants_data)
    actual_total_tau = sum(sum(r) for r in tau_new)
    assert abs(expected_total_tau - actual_total_tau) < 1e-9

    print("=== TASK 7 VERIFICATION (Variant 14, ACO TSP) ===")
    print(f"Params: alpha={ALPHA}, beta={BETA}, rho={RHO}, start={START_CITY}, L_min={L_MIN}")
    print(f"Exact TSP optimum: L* = {exact_len}, tour = {' -> '.join(map(str, exact_tour))}")
    for a in ants_data:
        print(
            f"Ant {a['ant']}: tour={' -> '.join(map(str, a['tour']))}, "
            f"L={a['length']} ({'+'.join(map(str, a['edge_lens']))}), "
            f"delta_tau = {L_MIN}/{a['length']} = {a['delta_tau']:.4f}"
        )
    print("\nUpdated pheromone matrix tau'(t+1):")
    for i, row in enumerate(tau_new, 1):
        print(f"  row {i}: " + "  ".join(f"{v:.4f}" for v in row))
    print(f"Total pheromone conservation check: {actual_total_tau:.6f} == {expected_total_tau:.6f}")
    print("ALL TASK 7 CHECKS PASSED!")

    out_data = {
        "N": N_VAR,
        "D": D,
        "TAU": TAU,
        "alpha": ALPHA,
        "beta": BETA,
        "rho": RHO,
        "start": START_CITY,
        "L_min": L_MIN,
        "prng": ANT_PRNG,
        "exact_tsp": {"length": exact_len, "tour": exact_tour},
        "ants": ants_data,
        "delta_total": delta_total,
        "tau_new": tau_new,
    }
    (WORK_DIR / "out/sections/task07.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
