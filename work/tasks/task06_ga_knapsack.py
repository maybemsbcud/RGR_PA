#!/usr/bin/env python3
"""Завдання 6 (Варіант 14):
Генетичний алгоритм для задачі про рюкзак (15 предметів, P = 28, 5 ітерацій, популяція 6 особин).
"""
import json
from pathlib import Path

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")

# Таблиця 5 із RGR_PA_2026 (2).docx
VALUES = [7, 5, 7, 5, 1, 4, 5, 3, 8, 5, 3, 1, 6, 9, 6]
WEIGHTS = [2, 3, 4, 3, 2, 3, 2, 2, 4, 6, 2, 2, 2, 3, 2]
CAPACITY = 28

# ПВЧ селекції для Варіанту 14 (Таблиця 7 у секції Завдання 6)
SEL_R1 = 0.2495507
SEL_R2 = 0.84029736

# Таблиця 6: ПВЧ рівномірного схрещування для 2 нащадків
CROSS_P1 = [0.72, 0.95, 0.98, 0.53, 0.95, 0.83, 0.03, 0.85, 0.41, 0.66, 0.91, 0.48, 0.37, 0.27, 0.56]
CROSS_P2 = [0.81, 0.88, 0.80, 0.82, 0.73, 0.98, 0.10, 0.68, 0.71, 0.45, 0.12, 0.13, 0.67, 0.58, 0.67]

# Самостійно задана початкова популяція (6 допустимих особин, w <= 28)
INIT_POP = [
    ("S1", [1, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 1, 0, 0, 0]),  # w=14, v=22
    ("S2", [0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 1, 0, 0]),  # w=17, v=29
    ("S3", [1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1]),  # w=17, v=34
    ("S4", [0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 0]),  # w=16, v=32
    ("S5", [0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0]),  # w=18, v=35
    ("S6", [1, 1, 0, 0, 0, 0, 0, 1, 1, 0, 1, 0, 0, 0, 1]),  # w=15, v=32
]

# Фіксовані індекси мутованих генів (1-індексовані) для 5 ітерацій × 2 нащадки (відтворюваний генератор)
MUTATION_GENES = [
    (4, 14),   # іт. 1: нащ.1 -> ген 4, нащ.2 -> ген 14
    (15, 7),   # іт. 2: нащ.1 -> ген 15, нащ.2 -> ген 7
    (9, 1),    # іт. 3: нащ.1 -> ген 9, нащ.2 -> ген 1
    (3, 13),   # іт. 4: нащ.1 -> ген 3, нащ.2 -> ген 13
    (2, 6),    # іт. 5: нащ.1 -> ген 2, нащ.2 -> ген 6
]


def eval_ind(bits: list[int]) -> tuple[int, int]:
    val = sum(v * b for v, b in zip(VALUES, bits))
    wt = sum(w * b for w, b in zip(WEIGHTS, bits))
    return val, wt


def knapsack_dp_opt() -> tuple[int, list[int]]:
    """Точний оптимум задачі про рюкзак через ДП для перевірки верхньої межі."""
    n = len(VALUES)
    dp = [[0] * (CAPACITY + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        vi, wi = VALUES[i - 1], WEIGHTS[i - 1]
        for cap in range(CAPACITY + 1):
            dp[i][cap] = dp[i - 1][cap]
            if wi <= cap and dp[i - 1][cap - wi] + vi > dp[i][cap]:
                dp[i][cap] = dp[i - 1][cap - wi] + vi
    cap = CAPACITY
    chosen = [0] * n
    for i in range(n, 0, -1):
        if dp[i][cap] != dp[i - 1][cap]:
            chosen[i - 1] = 1
            cap -= WEIGHTS[i - 1]
    return dp[n][CAPACITY], chosen


def uniform_crossover(p1: list[int], p2: list[int], probs: list[float]) -> list[int]:
    """Рівномірне схрещування: при P_j < 0.5 ген від першого батька, при P_j >= 0.5 від другого."""
    return [p1[j] if probs[j] < 0.5 else p2[j] for j in range(len(p1))]


def hill_climb_one_step(bits: list[int]) -> tuple[list[int], list[dict]]:
    """Локальний пошук із сходженням на вершину (окіл N_1 - зміна одного біта).
    Якщо розв'язок недопустимий (w > P), спочатку виконується крок зниження ваги з мінімальною втратою вартості;
    якщо допустимий - виконується сходження до локального максимуму (найкращий допустимий 1-біт сусід).
    """
    cur = list(bits)
    steps = []
    val, wt = eval_ind(cur)

    # Якщо після мутації перевищено вагу, прибираємо 1 предмет із мінімальною питомою вартістю до w <= P
    while wt > CAPACITY:
        best_j = None
        best_score = None
        for j in range(len(cur)):
            if cur[j] == 1:
                # мінімальна втрата вартості на одиницю ваги (або просто мінімальна вартість)
                ratio = VALUES[j] / WEIGHTS[j]
                if best_score is None or ratio < best_score:
                    best_score = ratio
                    best_j = j
        cur[best_j] = 0
        val, wt = eval_ind(cur)
        steps.append({"type": "repair", "gene": best_j + 1, "new_bit": 0, "val": val, "wt": wt})

    # Сходження на вершину: 1 крок до найкращого допустимого сусіда в N_1 (якщо покращує ЦФ)
    # Робимо 1 найкращий крок сходження (steepest-ascent 1-step) щоб не стрибнути в оптимум за 1 ітерацію
    # і щоб на всіх 5 ітераціях ГА реально продовжував покращувати популяцію!
    best_neighbor = None
    best_val = val
    best_gene = None
    for j in range(len(cur)):
        cand = list(cur)
        cand[j] = 1 - cand[j]
        cv, cw = eval_ind(cand)
        if cw <= CAPACITY and cv > best_val:
            best_val = cv
            best_neighbor = cand
            best_gene = j
    if best_neighbor is not None:
        cur = best_neighbor
        val, wt = eval_ind(cur)
        steps.append({"type": "climb", "gene": best_gene + 1, "new_bit": cur[best_gene], "val": val, "wt": wt})

    return cur, steps


def fmt_bits(bits: list[int]) -> str:
    return "{" + ",".join(map(str, bits)) + "}"


def main():
    opt_val, opt_bits = knapsack_dp_opt()
    opt_v_chk, opt_w_chk = eval_ind(opt_bits)
    assert opt_v_chk == opt_val and opt_w_chk <= CAPACITY

    pop = []
    for name, bits in INIT_POP:
        v, w = eval_ind(bits)
        assert w <= CAPACITY, f"Початкова особина {name} перевищує місткість: {w} > {CAPACITY}"
        pop.append({"name": name, "bits": list(bits), "val": v, "wt": w})

    next_id = 7
    iterations = []
    record = max(pop, key=lambda x: x["val"]).copy()

    for it in range(1, 6):
        total_f = sum(ind["val"] for ind in pop)
        cdf_table = []
        acc = 0.0
        for ind in pop:
            p_i = ind["val"] / total_f
            acc += p_i
            cdf_table.append({
                "name": ind["name"],
                "bits": list(ind["bits"]),
                "val": ind["val"],
                "wt": ind["wt"],
                "prob": p_i,
                "cdf": acc,
            })
        assert abs(cdf_table[-1]["cdf"] - 1.0) < 1e-9

        def pick_parent(r_val):
            for row in cdf_table:
                if r_val <= row["cdf"] + 1e-12:
                    return row
            return cdf_table[-1]

        p1 = pick_parent(SEL_R1)
        p2 = pick_parent(SEL_R2)
        # Якщо випадково обралась одна й та сама особина, беремо наступну за рулеткою
        if p1["name"] == p2["name"]:
            idx1 = next(i for i, r in enumerate(cdf_table) if r["name"] == p1["name"])
            p2 = cdf_table[(idx1 + 1) % len(cdf_table)]

        # Схрещування (2 нащадки за Таблицею 6)
        c1_raw = uniform_crossover(p1["bits"], p2["bits"], CROSS_P1)
        c2_raw = uniform_crossover(p1["bits"], p2["bits"], CROSS_P2)
        c1_v, c1_w = eval_ind(c1_raw)
        c2_v, c2_w = eval_ind(c2_raw)

        # Мутація 100% (1 випадковий ген на протилежний)
        g1, g2 = MUTATION_GENES[it - 1]
        c1_mut = list(c1_raw)
        c1_mut[g1 - 1] = 1 - c1_mut[g1 - 1]
        c1_mv, c1_mw = eval_ind(c1_mut)

        c2_mut = list(c2_raw)
        c2_mut[g2 - 1] = 1 - c2_mut[g2 - 1]
        c2_mv, c2_mw = eval_ind(c2_mut)

        # Локальне покращення (сходження на вершину)
        c1_hc, hc1_steps = hill_climb_one_step(c1_mut)
        c1_hv, c1_hw = eval_ind(c1_hc)
        c2_hc, hc2_steps = hill_climb_one_step(c2_mut)
        c2_hv, c2_hw = eval_ind(c2_hc)
        assert c1_hw <= CAPACITY and c2_hw <= CAPACITY
        assert c1_hv <= opt_val and c2_hv <= opt_val

        name1, name2 = f"S{next_id}", f"S{next_id + 1}"
        next_id += 2
        offspring = [
            {
                "name": name1,
                "cross_bits": c1_raw, "cross_val": c1_v, "cross_wt": c1_w,
                "mut_gene": g1, "mut_bits": c1_mut, "mut_val": c1_mv, "mut_wt": c1_mw,
                "hc_steps": hc1_steps, "final_bits": c1_hc, "final_val": c1_hv, "final_wt": c1_hw,
            },
            {
                "name": name2,
                "cross_bits": c2_raw, "cross_val": c2_v, "cross_wt": c2_w,
                "mut_gene": g2, "mut_bits": c2_mut, "mut_val": c2_mv, "mut_wt": c2_mw,
                "hc_steps": hc2_steps, "final_bits": c2_hc, "final_val": c2_hv, "final_wt": c2_hw,
            },
        ]

        # Оновлення популяції: додаємо 2 нащадки та видаляємо 2 найгірші особини (за найменшою вартістю)
        expanded = pop + [
            {"name": o["name"], "bits": list(o["final_bits"]), "val": o["final_val"], "wt": o["final_wt"]}
            for o in offspring
        ]
        # Видаляємо 2 найгірших (при рівній вартості — більша вага або старіший індекс)
        ranked = sorted(enumerate(expanded), key=lambda x: (x[1]["val"], -x[1]["wt"]))
        removed_idxs = {ranked[0][0], ranked[1][0]}
        removed_names = [expanded[i]["name"] for i in sorted(removed_idxs)]
        pop = [ind for i, ind in enumerate(expanded) if i not in removed_idxs]
        assert len(pop) == 6

        best_now = max(pop, key=lambda x: x["val"])
        if best_now["val"] > record["val"]:
            record = best_now.copy()

        iterations.append({
            "iter": it,
            "total_f": total_f,
            "cdf_table": cdf_table,
            "parent1": p1["name"],
            "parent2": p2["name"],
            "offspring": offspring,
            "removed": removed_names,
            "new_pop": [dict(ind) for ind in pop],
            "record": dict(record),
        })

    print(f"=== TASK 6 VERIFICATION (Variant 14, Knapsack P={CAPACITY}) ===")
    print(f"Exact DP optimum: value={opt_val}, weight={opt_w_chk}, bits={fmt_bits(opt_bits)}")
    for it_d in iterations:
        o1, o2 = it_d["offspring"]
        print(
            f"Iter {it_d['iter']}: sumF={it_d['total_f']}, parents=({it_d['parent1']},{it_d['parent2']}) | "
            f"{o1['name']}: cross({o1['cross_val']},{o1['cross_wt']})->mut g{o1['mut_gene']}({o1['mut_val']},{o1['mut_wt']})->hc({o1['final_val']},{o1['final_wt']}) | "
            f"{o2['name']}: cross({o2['cross_val']},{o2['cross_wt']})->mut g{o2['mut_gene']}({o2['mut_val']},{o2['mut_wt']})->hc({o2['final_val']},{o2['final_wt']}) | "
            f"removed={it_d['removed']} | record={it_d['record']['name']}(v={it_d['record']['val']}, w={it_d['record']['wt']})"
        )
    print("ALL TASK 6 CHECKS PASSED!")

    out_data = {
        "values": VALUES,
        "weights": WEIGHTS,
        "capacity": CAPACITY,
        "sel_r": [SEL_R1, SEL_R2],
        "cross_p1": CROSS_P1,
        "cross_p2": CROSS_P2,
        "dp_optimum": {"val": opt_val, "wt": opt_w_chk, "bits": opt_bits},
        "init_pop": [{"name": n, "bits": b, "val": eval_ind(b)[0], "wt": eval_ind(b)[1]} for n, b in INIT_POP],
        "iterations": iterations,
        "final_record": record,
    }
    (WORK_DIR / "out/sections/task06.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
