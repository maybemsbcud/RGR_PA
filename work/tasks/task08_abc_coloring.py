#!/usr/bin/env python3
"""Завдання 8 (Варіант 14):
Розфарбування графа Клебша (image2.png, 16 вершин, 40 ребер, 5-регулярний)
Бджолиним (ABC) алгоритмом за слайдами 78-90 лекції л56.
Параметри Варіанту 14 (Таблиця 8): 1 розвідник, 8 фуражирів, евристика B2.
"""
import json
import math
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from common import drawio_style as ds

# Точний граф із image2.png (граф Клебша srg(16, 5, 0, 2): 16 вершин, 40 ребер)
ADJ = {
    1:  [4, 5, 6, 10, 13],
    2:  [5, 6, 7, 8, 15],
    3:  [4, 5, 8, 9, 16],
    4:  [1, 3, 7, 14, 15],
    5:  [1, 2, 3, 11, 12],
    6:  [1, 2, 9, 14, 16],
    7:  [2, 4, 9, 10, 12],
    8:  [2, 3, 10, 13, 14],
    9:  [3, 6, 7, 11, 13],
    10: [1, 7, 8, 11, 16],
    11: [5, 9, 10, 14, 15],
    12: [5, 7, 13, 14, 16],
    13: [1, 8, 9, 12, 15],
    14: [4, 6, 8, 11, 12],
    15: [2, 4, 11, 13, 16],
    16: [3, 6, 10, 12, 15],
}

# Геометрія вершин точно відповідає image2.png
POS = {
    1:  (5.0, 9.6),
    2:  (3.0, 7.8),
    3:  (7.0, 7.8),
    4:  (0.6, 6.4),
    5:  (5.0, 6.3),
    6:  (9.4, 6.4),
    7:  (3.8, 5.3),
    8:  (5.0, 4.9),
    9:  (6.2, 5.3),
    10: (1.8, 3.9),
    11: (4.2, 3.8),
    12: (5.8, 3.8),
    13: (8.2, 3.9),
    14: (5.0, 1.5),
    15: (2.3, 1.1),
    16: (7.7, 1.1),
}

ALL_COLORS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]
COLOR_NAMES = {
    "C1": "Червоний (C1)",
    "C2": "Зелений (C2)",
    "C3": "Синій (C3)",
    "C4": "Жовтий (C4)",
    "C5": "Фіолетовий (C5)",
}
COLOR_FILL = {
    None: "#FFFFFF",
    "SCOUT": "#D9D9D9",
    "C1": "#FADBD8",
    "C2": "#D4EFDF",
    "C3": "#D6EAF8",
    "C4": "#FCF3CF",
    "C5": "#E8DAEF",
}


def verify_graph():
    for u in range(1, 17):
        assert len(ADJ[u]) == 5
        for v in ADJ[u]:
            assert u in ADJ[v]
    for u in range(1, 17):
        for v in range(u + 1, 17):
            common = len(set(ADJ[u]) & set(ADJ[v]))
            assert common == (0 if v in ADJ[u] else 2)


def lowest_valid_color(v, coloring, used_colors):
    forbidden = {coloring[nb] for nb in ADJ[v] if coloring[nb] is not None}
    for c in used_colors:
        if c not in forbidden:
            return c, False
    for c in ALL_COLORS:
        if c not in forbidden and c not in used_colors:
            used_colors.append(c)
            return c, True
    raise RuntimeError("Недостатньо кольорів у палітрі!")


def run_abc_b2(n_scouts=1, n_onlookers=8):
    """ABC-алгоритм (Chahkandi & Mirzaei, слайди 78-90 л56):
    1 розвідник, 8 фуражирів, евристика B2 (вибір невідвіданої вершини з максимальним
    ступенем насичення sat(v) — кількістю різних кольорів серед сусідів; при рівності —
    найбільше нерозфарбованих сусідів, далі менший номер).
    """
    coloring = {v: None for v in range(1, 17)}
    nectar = {v: len(ADJ[v]) for v in range(1, 17)}  # початковий нектар = степінь вершини (5)
    used_colors: list[str] = []
    iterations = []

    it_num = 0
    while any(coloring[v] is None for v in range(1, 17)):
        it_num += 1
        # Вибір вершини розвідником за евристикою B2 серед вершин із nectar > 0
        # (пріоритет нерозфарбованим вершинам із max sat(v), далі max uncolored neighbors, далі min id)
        candidates = [v for v in range(1, 17) if nectar[v] > 0 and coloring[v] is None]
        if not candidates:
            candidates = [v for v in range(1, 17) if nectar[v] > 0]

        def b2_key(v):
            sat = len({coloring[nb] for nb in ADJ[v] if coloring[nb] is not None})
            uncol_nbs = sum(1 for nb in ADJ[v] if coloring[nb] is None)
            return (sat, uncol_nbs, nectar[v], -v)

        scout_v = max(candidates, key=b2_key)
        sat_val = len({coloring[nb] for nb in ADJ[scout_v] if coloring[nb] is not None})
        uncol_nbs_before = [nb for nb in ADJ[scout_v] if coloring[nb] is None]

        # Крок 1: анулюємо колір обраної вершини (якщо був)
        coloring[scout_v] = None

        # Крок 2: відправка фуражирів (не більше степеня вершини та не більше n_onlookers)
        sent = min(n_onlookers, len(ADJ[scout_v]))

        # Кроки 3-6: фуражири розфарбовують суміжні нерозфарбовані вершини (або перевіряють сусідів)
        # Відсортуємо нерозфарбованих сусідів за B2 (більш насичені першими) для мінімізації кольорів
        nbs_to_color = sorted(
            uncol_nbs_before,
            key=lambda u: (-len({coloring[w] for w in ADJ[u] if coloring[w] is not None}), u),
        )[:sent]

        nb_actions = []
        for nb in nbs_to_color:
            col, is_new = lowest_valid_color(nb, coloring, used_colors)
            coloring[nb] = col
            nb_actions.append({"v": nb, "color": col, "new_color": is_new})

        # Крок 7: розфарбування самої цільової вершини scout_v
        scout_col, scout_new = lowest_valid_color(scout_v, coloring, used_colors)
        coloring[scout_v] = scout_col

        # Крок 8: нектар обробленої вершини встановлюється в 0
        nectar[scout_v] = 0
        # Для вже розфарбованих сусідів також перевіряємо стан (усі сусіди, чиї власні сусіди розфарбовані, не потребують візиту)
        colored_count = sum(1 for v in range(1, 17) if coloring[v] is not None)

        iterations.append({
            "iter": it_num,
            "scout_v": scout_v,
            "sat_before": sat_val,
            "sent_onlookers": sent,
            "neighbors_all": list(ADJ[scout_v]),
            "nb_actions": nb_actions,
            "scout_color": scout_col,
            "scout_new_color": scout_new,
            "used_colors": list(used_colors),
            "colored_count": colored_count,
            "coloring_snapshot": {str(k): coloring[k] for k in range(1, 17)},
        })

    # Верифікація коректності фінального розфарбування
    assert all(coloring[v] is not None for v in range(1, 17)), "Лишились нерозфарбовані вершини!"
    for u in range(1, 17):
        for v in ADJ[u]:
            assert coloring[u] != coloring[v], f"Конфлікт на ребрі ({u}, {v}): {coloring[u]}"

    return coloring, used_colors, iterations


def draw_clebsch_on_ax(ax, coloring_snap: dict, scout_v: int | None = None,
                       highlighted_nbs: set[int] | None = None, title: str | None = None,
                       show_legend: bool = False, used_colors: list[str] | None = None):
    highlighted_nbs = highlighted_nbs or set()
    # Ребра
    for u in range(1, 17):
        for v in ADJ[u]:
            if u < v:
                x1, y1 = POS[u]
                x2, y2 = POS[v]
                is_hi = (scout_v in (u, v))
                ax.plot(
                    [x1, x2], [y1, y2],
                    color="#000000" if is_hi else "#666666",
                    linewidth=1.15 if is_hi else 0.55,
                    zorder=1,
                )

    # Вершини
    for v in range(1, 17):
        x, y = POS[v]
        col = coloring_snap.get(str(v))
        fc = COLOR_FILL.get(col, "#FFFFFF")
        lw = 1.8 if v == scout_v else (1.3 if v in highlighted_nbs else 0.9)
        lbl = f"{v}\n{col}" if col else str(v)
        ds.draw_circle_node(
            ax, x, y, 0.40, lbl,
            facecolor=fc, edgecolor="#000000", lw=lw,
            fontsize=6.5 if col else 7.2, bold=(v == scout_v),
        )

    if show_legend and used_colors:
        for idx, c in enumerate(used_colors):
            lx = 0.6 + idx * 2.35
            ds.draw_rect_node(ax, lx, 0.05, 0.34, 0.28, "", facecolor=COLOR_FILL[c], edgecolor="#000000", lw=0.8)
            ax.text(lx + 0.24, 0.05, COLOR_NAMES.get(c, c), ha="left", va="center", fontsize=7.6, color="#000000")
        ax.set_ylim(-0.35, 10.25)
    else:
        ax.set_ylim(0.45, 10.25)

    ax.set_xlim(-0.05, 10.05)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=8.4, pad=3, fontweight="normal")


def main():
    verify_graph()
    coloring, used_colors, iterations = run_abc_b2(n_scouts=1, n_onlookers=8)

    print("=== TASK 8 VERIFICATION (Variant 14, ABC Coloring, 1 scout, 8 onlookers, B2) ===")
    print(f"Graph: Clebsch srg(16,5,0,2), 16 vertices, 40 edges (chi = 4)")
    print(f"Total iterations: {len(iterations)}, colors used: {len(used_colors)} ({used_colors})")
    for it in iterations:
        nbs_s = ", ".join(f"v{a['v']}={a['color']}" for a in it["nb_actions"]) or "всі сусіди вже розфарбовані"
        print(
            f"  Iter {it['iter']}: scout=v{it['scout_v']} (sat={it['sat_before']}, sent={it['sent_onlookers']}) | "
            f"nbs: [{nbs_s}] | scout-> {it['scout_color']} | colored={it['colored_count']}/16 | used={it['used_colors']}"
        )
    print("Final coloring:", {k: coloring[k] for k in range(1, 17)})

    # Рендеримо компактну сітку проміжних ітерацій (2x2 або рядок) + окремий чіткий фінальний граф
    inter_iters = iterations[:-1]
    n_inter = len(inter_iters)
    cols = min(2, max(1, n_inter))
    rows = math.ceil(n_inter / cols) if n_inter else 1
    fig, axes = plt.subplots(rows, cols, figsize=(5.4 * cols, 4.8 * rows))
    if n_inter == 1:
        axes_flat = [axes]
    else:
        axes_flat = list(axes.flat)
    for ax, it in zip(axes_flat, inter_iters):
        hi_nbs = {a["v"] for a in it["nb_actions"]}
        draw_clebsch_on_ax(
            ax,
            it["coloring_snapshot"],
            scout_v=it["scout_v"],
            highlighted_nbs=hi_nbs,
            title=f"Ітерація {it['iter']}: розвідник v{it['scout_v']} ({it['scout_color']}), розфарбовано {it['colored_count']}/16",
        )
    for ax in axes_flat[n_inter:]:
        ax.axis("off")
    fig.tight_layout(pad=0.6)
    steps_img = ds.save_fig(fig, WORK_DIR / "out/figures/t08_abc_steps.png")

    # Фінальний граф з легендою
    fig2, ax2 = plt.subplots(figsize=(7.6, 7.6))
    last = iterations[-1]
    draw_clebsch_on_ax(
        ax2,
        last["coloring_snapshot"],
        scout_v=None,
        show_legend=True,
        used_colors=used_colors,
    )
    final_img = ds.save_fig(fig2, WORK_DIR / "out/figures/t08_abc_final.png")

    print("Rendered:", steps_img.name, final_img.name)

    out_data = {
        "n_vertices": 16,
        "n_edges": 40,
        "n_scouts": 1,
        "n_onlookers": 8,
        "heuristic": "B2",
        "used_colors": used_colors,
        "chromatic_found": len(used_colors),
        "iterations": iterations,
        "final_coloring": {str(k): coloring[k] for k in range(1, 17)},
        "figures": {
            "steps": str(steps_img),
            "final": str(final_img),
        },
    }
    (WORK_DIR / "out/sections/task08.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL TASK 8 CHECKS PASSED!")


if __name__ == "__main__":
    main()
