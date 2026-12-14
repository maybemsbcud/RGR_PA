#!/usr/bin/env python3
"""Завдання 3 (Варіант 14, парний — за спаданням):
Багатофазне сортування (Фібоначчі 2-го порядку, m=4 файли T1..T4) + порівняння з k-шляховим злиттям.
"""
import json
import sys
from pathlib import Path

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from tasks.task02_balanced_merge import (
    SEQ,
    extract_natural_runs_desc,
    merge_k_runs_desc,
    direct_k_way_merge_desc,
)


def fib_order_p(p: int, count: int) -> list[int]:
    """Числа Фібоначчі порядку p за лекцією TA1: p нулів, (p+1)-й = 1, далі сума p+1 попередніх."""
    seq = [0] * p + [1]
    while len(seq) < count:
        seq.append(sum(seq[-(p + 1):]))
    return seq


def polyphase_fib2_desc(arr: list[int]) -> dict:
    runs = extract_natural_runs_desc(arr)
    n_runs = len(runs)

    # Послідовність Фібоначчі 2-го порядку (p=2, m=4 файли: 3 вхідні + 1 вихідний)
    f2 = fib_order_p(2, 10)  # [0, 0, 1, 1, 2, 4, 7, 13, 24, 44]

    # Будуємо ідеальні рівні розподілу для m=4 (3 активні файли)
    levels = []
    cur_dist = (1, 0, 0)
    levels.append(cur_dist)
    while sum(cur_dist) < n_runs:
        a, b, c = cur_dist
        cur_dist = (a + b, a + c, a)
        levels.append(cur_dist)

    target_counts = cur_dist  # Для n_runs=9 це рівно (4, 3, 2)
    dummies_needed = sum(target_counts) - n_runs
    assert dummies_needed == 0, f"Очікувалось 0 фіктивних серій для 9 серій, отримано {dummies_needed}"

    # Початковий розподіл серій по T1(4), T2(3), T3(2), T4(0)
    tapes: dict[str, list[list[int]]] = {
        "T1": [list(r) for r in runs[0:4]],
        "T2": [list(r) for r in runs[4:7]],
        "T3": [list(r) for r in runs[7:9]],
        "T4": [],
    }
    names = ["T1", "T2", "T3", "T4"]

    phases = []
    phases.append({
        "phase": "Розподіл",
        "action": f"Розподіл 9 серій за ідеальним розподілом Фібоначчі 2-го порядку {target_counts} (фіктивних серій: 0)",
        "counts": {k: len(tapes[k]) for k in names},
        "tapes": {k: [list(r) for r in tapes[k]] for k in names},
        "writes": len(arr),
        "comparisons": 0,
    })

    total_writes = len(arr)
    total_comps = 0
    phase_num = 0

    while True:
        non_empty = [k for k in names if tapes[k]]
        if len(non_empty) == 1 and len(tapes[non_empty[0]]) == 1:
            final_tape = non_empty[0]
            result = tapes[final_tape][0]
            break

        phase_num += 1
        empty_tapes = [k for k in names if not tapes[k]]
        assert len(empty_tapes) == 1, f"Очікувався рівно 1 порожній файл, маємо {empty_tapes}"
        dst = empty_tapes[0]
        srcs = [k for k in names if k != dst]
        k_merge = min(len(tapes[s]) for s in srcs)

        phase_writes = 0
        phase_comps = 0
        merge_details = []
        for _ in range(k_merge):
            pulled = [tapes[s].pop(0) for s in srcs]
            merged, c = merge_k_runs_desc(pulled)
            tapes[dst].append(merged)
            phase_writes += len(merged)
            phase_comps += c
            merge_details.append({
                "from": dict(zip(srcs, pulled)),
                "to": dst,
                "output": list(merged),
                "comparisons": c,
            })

        total_writes += phase_writes
        total_comps += phase_comps
        phases.append({
            "phase": f"Фаза {phase_num}",
            "action": f"Злиття {k_merge} трійок серій із {', '.join(srcs)} у {dst}",
            "counts": {k: len(tapes[k]) for k in names},
            "tapes": {k: [list(r) for r in tapes[k]] for k in names},
            "merge_details": merge_details,
            "writes": phase_writes,
            "comparisons": phase_comps,
        })

    return {
        "fib2_seq": f2,
        "ideal_levels": [list(lv) for lv in levels],
        "target_distribution": list(target_counts),
        "dummies": dummies_needed,
        "initial_runs": runs,
        "phases": phases,
        "final_tape": final_tape,
        "result": result,
        "merge_phases": phase_num,
        "total_writes": total_writes,
        "total_comparisons": total_comps,
        "aux_files": 4,
    }


def main():
    expected = sorted(SEQ, reverse=True)
    poly = polyphase_fib2_desc(SEQ)
    kway = direct_k_way_merge_desc(SEQ)

    # Повна верифікація
    assert poly["result"] == expected, f"Помилка багатофазного сортування: {poly['result']}"
    assert kway["result"] == expected
    assert poly["merge_phases"] == 3
    assert poly["dummies"] == 0
    for ph in poly["phases"]:
        flat = [x for tlist in ph["tapes"].values() for run in tlist for x in run]
        assert sorted(flat, reverse=True) == expected, f"Втрата елементів у {ph['phase']}"
        for tname, rlist in ph["tapes"].items():
            for r in rlist:
                assert r == sorted(r, reverse=True), f"Невідсортована серія у {tname} на {ph['phase']}: {r}"

    print("=== TASK 3 VERIFICATION (Variant 14, Polyphase Fib-2, Descending) ===")
    print("Fib order 2:", poly["fib2_seq"])
    print("Ideal levels:", poly["ideal_levels"])
    print(f"Natural runs: {len(poly['initial_runs'])}, target dist: {poly['target_distribution']}, dummies: {poly['dummies']}")
    for ph in poly["phases"]:
        print(f"  {ph['phase']}: counts={ph['counts']}, writes={ph['writes']}, comps={ph['comparisons']}")
        for tn, rlist in ph["tapes"].items():
            print(f"    {tn}: {rlist}")
    print(f"Polyphase totals: phases={poly['merge_phases']}, writes={poly['total_writes']}, comps={poly['total_comparisons']}, files={poly['aux_files']}")
    print(f"k-way (k={kway['k']}) totals: passes={kway['merge_passes']}, writes={kway['total_writes']}, comps={kway['total_comparisons']}, files={kway['aux_files']}")
    print("ALL TASK 3 CHECKS PASSED!")

    out_file = WORK_DIR / "out/sections/task03.json"
    out_file.write_text(json.dumps({
        "seq": SEQ,
        "expected": expected,
        "polyphase": poly,
        "kway": kway,
    }, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
