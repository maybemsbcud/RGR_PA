#!/usr/bin/env python3
"""Завдання 5 (Варіант 14, парний — MRV евристика):
Розфарбування графа (image1.png) у 3 кольори алгоритмом Backtracking з MRV та без евристики,
побудова дерева пошуку, рендер розфарбованого графа та повна верифікація.
"""
import json
import sys
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from common import drawio_style as ds
from tasks.task05_code import (
    solve_backtracking_plain,
    solve_backtracking_mrv,
    get_available_colors,
)

# Граф із image1.png (14 вершин, 22 ребра)
EDGES = [
    (1, 12), (1, 14),
    (2, 3), (2, 4),
    (3, 4), (3, 6), (3, 10),
    (4, 5), (4, 6),
    (5, 7), (5, 8),
    (6, 7),
    (7, 8),
    (8, 9),
    (9, 11), (9, 12),
    (10, 11), (10, 13),
    (11, 12),
    (12, 13), (12, 14),
    (13, 14),
]

# Координати вершин, що точно відтворюють розкладку графа з image1.png
POS = {
    1: (1.1, 4.3),
    14: (2.6, 1.8),
    13: (4.3, 1.1),
    12: (3.4, 4.8),
    11: (5.2, 4.1),
    10: (6.0, 1.0),
    9: (3.0, 7.6),
    8: (4.4, 8.9),
    7: (5.6, 7.1),
    5: (7.0, 8.8),
    6: (6.8, 5.2),
    4: (8.7, 6.1),
    3: (7.8, 1.6),
    2: (9.2, 3.0),
}

COLORS = ["C1", "C2", "C3"]
COLOR_NAMES_UA = {"C1": "Синій (C1)", "C2": "Червоний (C2)", "C3": "Зелений (C3)"}
COLOR_FILL = {"C1": "#DCE8FC", "C2": "#FADBD8", "C3": "#D4EFDF"}


def build_adj(edges):
    g = {v: [] for v in range(1, 15)}
    for u, v in edges:
        g[u].append(v)
        g[v].append(u)
    for v in g:
        g[v].sort()
    return g


def verify_coloring(graph, coloring):
    assert coloring is not None, "Розфарбування не знайдено!"
    assert set(coloring.keys()) == set(graph.keys()), "Не всі вершини розфарбовані!"
    assert set(coloring.values()).issubset(set(COLORS)), "Використано більше 3 кольорів!"
    for u, nbs in graph.items():
        for v in nbs:
            assert coloring[u] != coloring[v], f"Конфлікт кольорів на ребрі ({u}, {v}): {coloring[u]}"


def build_mrv_tree_and_steps(graph):
    """Запускає MRV-backtracking і будує повну структуру дерева пошуку для діаграми."""
    vertices = sorted(graph.keys())
    assignment = {}
    nid_gen = [0]
    nodes = {}

    def mk(label, parent, status="active", dom_info=""):
        nid_gen[0] += 1
        nid = nid_gen[0]
        nodes[nid] = {
            "id": nid,
            "label": label,
            "parent": parent,
            "children": [],
            "status": status,  # root / assign / dead_end / solution
            "dom_info": dom_info,
        }
        if parent is not None:
            nodes[parent]["children"].append(nid)
        return nid

    root_id = mk("Старт\n{}", None, "root")
    steps_log = []

    def backtrack(parent_id):
        if len(assignment) == len(vertices):
            return True
        unassigned = [v for v in vertices if v not in assignment]
        best_v, best_dom = None, None
        for v in unassigned:
            dom = get_available_colors(graph, assignment, v, COLORS)
            if best_dom is None or len(dom) < len(best_dom):
                best_v, best_dom = v, dom
                if not best_dom:
                    break

        if not best_dom:
            mk(f"v{best_v}: ∅\n(відкат)", parent_id, "dead_end")
            steps_log.append({
                "step": len(steps_log) + 1,
                "vertex": best_v,
                "domain": [],
                "chosen": None,
                "action": f"Для v{best_v} немає допустимих кольорів (тупик, відкат)",
            })
            return False

        for idx_c, c in enumerate(best_dom):
            assignment[best_v] = c
            dom_str = "{" + ",".join(best_dom) + "}"
            cid = mk(f"v{best_v} = {c}\nD={dom_str}", parent_id, "assign")
            steps_log.append({
                "step": len(steps_log) + 1,
                "vertex": best_v,
                "domain": list(best_dom),
                "chosen": c,
                "action": f"MRV обрано v{best_v} (|D|={len(best_dom)}: {dom_str}), присвоєно {c}",
            })
            if backtrack(cid):
                nodes[cid]["status"] = "solution"
                # Додаємо нерозгорнуті альтернативні гілки з домену для повноти дерева пошуку
                for alt_c in best_dom[idx_c + 1:]:
                    mk(f"v{best_v} = {alt_c}\n(альтерн.)", parent_id, "alt")
                return True
            del assignment[best_v]
            nodes[cid]["status"] = "backtracked"
            steps_log.append({
                "step": len(steps_log) + 1,
                "vertex": best_v,
                "domain": list(best_dom),
                "chosen": c,
                "action": f"Відкат присвоєння v{best_v} = {c}",
            })
        return False

    ok = backtrack(root_id)
    assert ok
    return dict(assignment), nodes, steps_log


def render_search_tree(nodes: dict, out_path: Path) -> Path:
    """Рендерить дерево пошуку Backtracking + MRV у монохромному стилі draw.io."""
    pos = {}
    leaf_x = [0.0]

    def layout(nid, depth):
        ch = nodes[nid]["children"]
        if not ch:
            x = leaf_x[0]
            leaf_x[0] += 1.0
        else:
            xs = [layout(cid, depth + 1) for cid in ch]
            x = sum(xs) / len(xs)
        pos[nid] = (x, -depth)
        return x

    layout(1, 0)
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    width_leaves = max(xs) - min(xs) + 1
    depth_levels = int(-min(ys)) + 1

    fig, ax = plt.subplots(figsize=(10.2, 12.2))
    dx = 1.95
    dy = 1.05
    box_w = 1.62
    box_h = 0.62
    for nid, node in nodes.items():
        x1, y1 = pos[nid][0] * dx, pos[nid][1] * dy
        for cid in node["children"]:
            x2, y2 = pos[cid][0] * dx, pos[cid][1] * dy
            cst = nodes[cid]["status"]
            on_sol = cst == "solution"
            ds.draw_arrow(
                ax, x1, y1 - box_h / 2, x2, y2 + box_h / 2,
                lw=1.35 if on_sol else 0.75,
                linestyle="--" if cst in ("dead_end", "backtracked", "alt") else "-",
                mutation_scale=8.5,
            )

    for nid, node in nodes.items():
        x, y = pos[nid][0] * dx, pos[nid][1] * dy
        st = node["status"]
        ds.draw_rect_node(
            ax, x, y, box_w, box_h, node["label"],
            facecolor="#FFFFFF",
            edgecolor="#000000",
            lw=1.35 if st in ("solution", "root") else 0.75,
            linestyle="--" if st in ("dead_end", "alt") else "-",
            fontsize=7.2,
            bold=False,
            rounded=False,
        )

    all_x = [p[0] * dx for p in pos.values()]
    all_y = [p[1] * dy for p in pos.values()]
    ax.set_xlim(min(all_x) - box_w * 0.75, max(all_x) + box_w * 0.75)
    ax.set_ylim(min(all_y) - box_h * 0.8, max(all_y) + box_h * 0.8)
    ax.axis("off")
    return ds.save_fig(fig, out_path)


def render_colored_graph(coloring: dict, out_path: Path) -> Path:
    """Рендерить розфарбований граф із точною геометрією image1.png у стриманому стилі."""
    fig, ax = plt.subplots(figsize=(8.2, 5.4))
    for u, v in EDGES:
        x1, y1 = POS[u]
        x2, y2 = POS[v]
        ax.plot([x1, x2], [y1, y2], color="#000000", linewidth=0.95, zorder=1)

    for v, (x, y) in POS.items():
        c = coloring[v]
        ds.draw_circle_node(
            ax, x, y, 0.44, f"{v}\n({c})",
            facecolor=COLOR_FILL[c],
            edgecolor="#000000",
            lw=1.0,
            fontsize=8.0,
            bold=False,
        )

    # Стримана легенда внизу зліва (із достатнім інтервалом)
    for idx, c in enumerate(COLORS):
        lx = 0.7 + idx * 3.1
        ds.draw_rect_node(ax, lx, 0.05, 0.35, 0.28, "", facecolor=COLOR_FILL[c], edgecolor="#000000", lw=0.8)
        ax.text(lx + 0.28, 0.05, COLOR_NAMES_UA[c], ha="left", va="center", fontsize=8.0, color="#000000")

    ax.set_xlim(0.2, 10.0)
    ax.set_ylim(-0.35, 9.65)
    ax.set_aspect("equal")
    ax.axis("off")
    return ds.save_fig(fig, out_path)


def main():
    graph = build_adj(EDGES)
    assert len(graph) == 14
    assert sum(len(nbs) for nbs in graph.values()) == 2 * len(EDGES) == 44

    # Заміряємо час усереднено за 500 запусків для коректного порівняння
    t0 = time.perf_counter()
    for _ in range(500):
        sol_plain, st_plain, _ = solve_backtracking_plain(graph, COLORS)
    t_plain_ms = (time.perf_counter() - t0) * 1000 / 500

    t0 = time.perf_counter()
    for _ in range(500):
        sol_mrv, st_mrv, _ = solve_backtracking_mrv(graph, COLORS)
    t_mrv_ms = (time.perf_counter() - t0) * 1000 / 500

    # Також для порівняння покажемо поведінку plain-backtracking на «невдалому» порядку (якщо 1..14 виявиться легким)
    verify_coloring(graph, sol_plain)
    verify_coloring(graph, sol_mrv)

    sol_tree, nodes, steps_log = build_mrv_tree_and_steps(graph)
    verify_coloring(graph, sol_tree)
    assert sol_tree == sol_mrv, "Розв'язки MRV мають збігатися!"

    tree_img = render_search_tree(nodes, WORK_DIR / "out/figures/t05_mrv_tree.png")
    graph_img = render_colored_graph(sol_mrv, WORK_DIR / "out/figures/t05_colored_graph.png")

    print("=== TASK 5 VERIFICATION (Variant 14, 3-Coloring Backtracking + MRV) ===")
    print(f"Graph: 14 vertices, {len(EDGES)} edges")
    print(f"Plain (1..14): nodes={st_plain['nodes']}, backtracks={st_plain['backtracks']}, checks={st_plain['checks']}, avg_ms={t_plain_ms:.4f}")
    print(f"MRV          : nodes={st_mrv['nodes']}, backtracks={st_mrv['backtracks']}, checks={st_mrv['checks']}, avg_ms={t_mrv_ms:.4f}")
    print(f"MRV tree nodes: {len(nodes)}, steps logged: {len(steps_log)}")
    print("MRV coloring:", {k: sol_mrv[k] for k in sorted(sol_mrv)})
    print("Plain coloring:", {k: sol_plain[k] for k in sorted(sol_plain)})
    print("Rendered:", tree_img.name, graph_img.name)

    out_data = {
        "edges": [list(e) for e in EDGES],
        "colors": COLORS,
        "mrv_coloring": {str(k): sol_mrv[k] for k in sorted(sol_mrv)},
        "plain_coloring": {str(k): sol_plain[k] for k in sorted(sol_plain)},
        "stats_plain": {**st_plain, "avg_ms": round(t_plain_ms, 4)},
        "stats_mrv": {**st_mrv, "avg_ms": round(t_mrv_ms, 4)},
        "tree_nodes_count": len(nodes),
        "steps_log": steps_log,
        "figures": {
            "tree": str(tree_img),
            "graph": str(graph_img),
        },
    }
    (WORK_DIR / "out/sections/task05.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL TASK 5 CHECKS PASSED!")


if __name__ == "__main__":
    main()
