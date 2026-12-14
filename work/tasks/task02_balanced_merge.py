#!/usr/bin/env python3
"""Завдання 2 (Варіант 14, парний — за спаданням):
1) Збалансоване багатошляхове злиття (6 файлів B1..B3, C1..C3).
2) Окреме k-шляхове злиття (k = кількість природних серій) + порівняння.
"""
import json
from pathlib import Path

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")

# Послідовність із Таблиці 3, Варіант 14
SEQ = [-31, -95, 90, 34, -37, 18, -44, 75, -20, 57, -69, -37, 39, 27, -25, -66, 87, -54, -16, -38]


def extract_natural_runs_desc(arr: list[int]) -> list[list[int]]:
    """Виділяє природні незростаючі серії (для сортування за спаданням)."""
    runs: list[list[int]] = []
    cur = [arr[0]]
    for x in arr[1:]:
        if x <= cur[-1]:
            cur.append(x)
        else:
            runs.append(cur)
            cur = [x]
    runs.append(cur)
    return runs


def merge_k_runs_desc(runs: list[list[int]]) -> tuple[list[int], int]:
    """Зливає k впорядкованих за спаданням серій, повертає (результат, к-ть порівнянь)."""
    active = [r for r in runs if r]
    ptrs = [0] * len(active)
    out: list[int] = []
    comps = 0
    total = sum(len(r) for r in active)
    while len(out) < total:
        cands = [i for i in range(len(active)) if ptrs[i] < len(active[i])]
        best_i = cands[0]
        for i in cands[1:]:
            comps += 1
            if active[i][ptrs[i]] > active[best_i][ptrs[best_i]]:
                best_i = i
        out.append(active[best_i][ptrs[best_i]])
        ptrs[best_i] += 1
    return out, comps


def balanced_6file_merge_desc(arr: list[int]) -> dict:
    runs = extract_natural_runs_desc(arr)
    B = [[], [], []]
    for idx, r in enumerate(runs):
        B[idx % 3].append(r)

    steps = []
    steps.append({
        "phase": "Розподіл",
        "direction": "A → B1, B2, B3",
        "files": {f"B{i+1}": [list(r) for r in B[i]] for i in range(3)},
        "writes": len(arr),
        "comparisons": 0,
    })

    src_name, dst_name = "B", "C"
    src = B
    total_writes = len(arr)
    total_comps = 0
    pass_num = 0

    while True:
        non_empty = [f for f in src if f]
        if len(non_empty) == 1 and len(non_empty[0]) == 1:
            result = non_empty[0][0]
            break

        pass_num += 1
        dst = [[], [], []]
        max_runs = max(len(f) for f in src)
        pass_comps = 0
        pass_writes = 0
        merge_details = []

        for r_idx in range(max_runs):
            to_merge = [src[f_i][r_idx] for f_i in range(3) if r_idx < len(src[f_i])]
            merged, c = merge_k_runs_desc(to_merge)
            target_f = r_idx % 3
            dst[target_f].append(merged)
            pass_comps += c
            pass_writes += len(merged)
            merge_details.append({
                "inputs": [list(x) for x in to_merge],
                "target": f"{dst_name}{target_f+1}",
                "output": list(merged),
                "comparisons": c,
            })

        total_writes += pass_writes
        total_comps += pass_comps
        steps.append({
            "phase": f"Прохід {pass_num}",
            "direction": f"{src_name}1..{src_name}3 → {dst_name}1..{dst_name}3",
            "files": {f"{dst_name}{i+1}": [list(r) for r in dst[i]] for i in range(3)},
            "merge_details": merge_details,
            "writes": pass_writes,
            "comparisons": pass_comps,
        })

        src = dst
        src_name, dst_name = dst_name, src_name

    return {
        "initial_runs": runs,
        "steps": steps,
        "result": result,
        "merge_passes": pass_num,
        "total_writes": total_writes,
        "total_comparisons": total_comps,
        "aux_files": 6,
    }


def direct_k_way_merge_desc(arr: list[int]) -> dict:
    """Однопрохідне k-шляхове злиття всіх k природних серій одночасно."""
    runs = extract_natural_runs_desc(arr)
    k = len(runs)
    ptrs = [0] * k
    out: list[int] = []
    trace = []
    total_comps = 0

    for step_idx in range(1, len(arr) + 1):
        heads = {i + 1: runs[i][ptrs[i]] for i in range(k) if ptrs[i] < len(runs[i])}
        active_ids = list(heads.keys())
        best_id = active_ids[0]
        step_comps = len(active_ids) - 1
        for rid in active_ids[1:]:
            if heads[rid] > heads[best_id]:
                best_id = rid
        total_comps += step_comps
        chosen_val = heads[best_id]
        out.append(chosen_val)
        ptrs[best_id - 1] += 1
        trace.append({
            "step": step_idx,
            "heads": heads,
            "chosen_run": best_id,
            "chosen_val": chosen_val,
            "comparisons": step_comps,
        })

    return {
        "k": k,
        "initial_runs": runs,
        "trace": trace,
        "result": out,
        "merge_passes": 1,
        "total_writes": 2 * len(arr),  # розподіл по k потоках + 1 запис у вихідний файл
        "total_comparisons": total_comps,
        "aux_files": k + 1,
    }


def main():
    expected = sorted(SEQ, reverse=True)
    bal = balanced_6file_merge_desc(SEQ)
    kway = direct_k_way_merge_desc(SEQ)

    # Повна верифікація
    assert len(SEQ) == 20
    assert sum(len(r) for r in bal["initial_runs"]) == 20
    for r in bal["initial_runs"]:
        assert r == sorted(r, reverse=True), f"Некоректна природна серія: {r}"
    assert bal["result"] == expected, f"Помилка збалансованого злиття: {bal['result']}"
    assert kway["result"] == expected, f"Помилка k-шляхового злиття: {kway['result']}"

    # Перевірка збереження мультимножини елементів на кожному кроці
    for st in bal["steps"]:
        flat = [x for flist in st["files"].values() for run in flist for x in run]
        assert sorted(flat, reverse=True) == expected, f"Втрата елементів на кроці {st['phase']}"

    print("=== TASK 2 VERIFICATION (Variant 14, Descending) ===")
    print("Input (20):", SEQ)
    print(f"Natural descending runs ({len(bal['initial_runs'])}):")
    for i, r in enumerate(bal["initial_runs"], 1):
        print(f"  R{i}: {r}")
    print("\nBalanced 6-file merge:")
    for st in bal["steps"]:
        print(f"  {st['phase']} ({st['direction']}): writes={st['writes']}, comps={st['comparisons']}")
        for fn, rlist in st["files"].items():
            print(f"    {fn}: {rlist}")
    print(f"Balanced totals: passes={bal['merge_passes']}, writes={bal['total_writes']}, comps={bal['total_comparisons']}, files={bal['aux_files']}")
    print(f"k-way (k={kway['k']}) totals: passes={kway['merge_passes']}, writes={kway['total_writes']}, comps={kway['total_comparisons']}, files={kway['aux_files']}")
    print("Sorted result:", bal["result"])
    print("ALL TASK 2 CHECKS PASSED!")

    out_file = WORK_DIR / "out/sections/task02.json"
    out_file.write_text(json.dumps({
        "seq": SEQ,
        "expected": expected,
        "balanced": bal,
        "kway": kway,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
