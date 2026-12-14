#!/usr/bin/env python3
"""Завдання 4 (Варіант 14, парний):
Пошук шляху мінімальної вартості у лабіринті алгоритмом RBFS з Манхеттенською евристикою.
Реалізація строго за слайдами 98-101 лекції TA2_2025 (лінійна пам'ять O(bd),
видалення забутих піддерев при відкаті та збереження оновленого f на батьківському вузлі).
"""
import json
import math
import sys
import zipfile
from collections import deque
from pathlib import Path
from lxml import etree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from common.docx_inserter import TEMPLATE_PATH
from common import drawio_style as ds

START = (4, 0)  # 14 % 10 = 4 у стовпці Var S
GOAL = (5, 9)   # 14 % 10 = 4 у стовпці Var F


def load_maze_from_docx() -> list[list[bool]]:
    with zipfile.ZipFile(TEMPLATE_PATH) as z:
        tree = etree.fromstring(z.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    t5 = tree.findall(".//w:tbl", ns)[4]
    rows = t5.findall("w:tr", ns)
    walls = []
    for r in rows[1:11]:
        cells = r.findall("w:tc", ns)[1:11]
        row_walls = []
        for c in cells:
            shd = c.find(".//w:shd", ns)
            fill = shd.attrib.get(f"{{{ns['w']}}}fill", "") if shd is not None else ""
            row_walls.append(bool(fill and fill.lower() not in ("auto", "ffffff", "none")))
        walls.append(row_walls)
    assert len(walls) == 10 and all(len(rw) == 10 for rw in walls)
    return walls


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def bfs_shortest(walls, start, goal):
    q = deque([(start, [start])])
    seen = {start}
    while q:
        (r, c), path = q.popleft()
        if (r, c) == goal:
            return path
        for dr, dc in [(0, 1), (1, 0), (-1, 0), (0, -1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 10 and 0 <= nc < 10 and not walls[nr][nc] and (nr, nc) not in seen:
                seen.add((nr, nc))
                q.append(((nr, nc), path + [(nr, nc)]))
    raise RuntimeError("No path found!")


def run_rbfs_live(walls, start, goal):
    """Класичний RBFS із фіксацією ключових знімків активного дерева пошуку."""
    move_order = [(0, 1), (1, 0), (-1, 0), (0, -1)]  # праворуч, вниз, вгору, ліворуч
    nid_gen = [0]

    def mk(state, g, f_val=None):
        nid_gen[0] += 1
        h = manhattan(state, goal)
        fv = g + h if f_val is None else f_val
        return {
            "id": nid_gen[0],
            "state": state,
            "g": g,
            "h": h,
            "f_init": g + h,
            "f": fv,
            "f_limit": None,
            "children": [],
        }

    def copy_tree(node):
        return {
            "id": node["id"],
            "state": list(node["state"]),
            "g": node["g"],
            "h": node["h"],
            "f_init": node["f_init"],
            "f": None if math.isinf(node["f"]) else node["f"],
            "f_limit": None if (node["f_limit"] is None or math.isinf(node["f_limit"])) else node["f_limit"],
            "has_limit": node["f_limit"] is not None,
            "children": [copy_tree(c) for c in node["children"]],
        }

    root = mk(start, 0)
    snapshots = {}
    stats = {"expands": 0, "unwinds": 0, "max_active_nodes": 1}
    phase_log = []

    def count_nodes(node):
        return 1 + sum(count_nodes(c) for c in node["children"])

    def rbfs(node, f_limit, path_set):
        node["f_limit"] = f_limit
        if node["state"] == goal:
            snapshots["final"] = copy_tree(root)
            phase_log.append(
                f"Досягнуто цільову вершину {goal}: g = {node['g']}, h = 0, f = {node['f']} <= f_limit = {f_limit}."
            )
            return [node["state"]], node["f"]

        r, c = node["state"]
        succs = []
        for dr, dc in move_order:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 10 and 0 <= nc < 10 and not walls[nr][nc] and (nr, nc) not in path_set:
                g_s = node["g"] + 1
                h_s = manhattan((nr, nc), goal)
                f_s = max(g_s + h_s, node["f"])
                succs.append(mk((nr, nc), g_s, f_s))

        node["children"] = succs
        stats["expands"] += 1
        cur_cnt = count_nodes(root)
        if cur_cnt > stats["max_active_nodes"]:
            stats["max_active_nodes"] = cur_cnt

        if not succs:
            return None, math.inf

        while True:
            succs.sort(key=lambda s: (s["f"], s["h"], s["id"]))
            best = succs[0]
            if best["f"] > f_limit:
                stats["unwinds"] += 1
                # Фіксуємо показові знімки на перших відкатах при порогах f_limit=10 і f_limit=12
                if "phase1" not in snapshots and f_limit == 10 and node["state"] == (5, 1):
                    snapshots["phase1"] = copy_tree(root)
                    phase_log.append(
                        f"Перший відкат при f_limit = 10 у вузлі (5,1): найкращий нащадок {best['state']} "
                        f"має f = {best['f']} > 10. Піддерево видаляється, у (5,1) повертається f = {best['f']}."
                    )
                elif "phase2" not in snapshots and f_limit == 12 and node["state"] == (6, 3):
                    snapshots["phase2"] = copy_tree(root)
                    phase_log.append(
                        f"Поглиблення до (6,3) при f_limit = 12: нащадки (5,3) та (7,3) мають f = {best['f']} > 12. "
                        f"Відкат із оновленням оцінки до f = {best['f']}."
                    )
                node["children"] = []
                return None, best["f"]

            alt = succs[1]["f"] if len(succs) > 1 else math.inf
            res, new_f = rbfs(best, min(f_limit, alt), path_set | {best["state"]})
            best["f"] = new_f
            if res is not None:
                return [node["state"]] + res, new_f

    path, final_f = rbfs(root, math.inf, {start})
    return path, final_f, stats, snapshots, phase_log


def _draw_snapshot_on_ax(ax, snap_root: dict, sol_path: list[tuple[int, int]] | None = None,
                         box_w: float = 1.25, box_h: float = 0.56, dx: float = 1.48, dy: float = 1.05,
                         fontsize: float = 7.2, title: str | None = None):
    """Малює знімок активного дерева RBFS у дефолтному монохромному стилі draw.io."""
    pos = {}
    leaf_x = [0.0]

    def layout(node, depth):
        ch = node["children"]
        if not ch:
            x = leaf_x[0]
            leaf_x[0] += 1.0
        else:
            xs = [layout(c, depth + 1) for c in ch]
            x = sum(xs) / len(xs)
        pos[node["id"]] = (x, -depth)
        return x

    layout(snap_root, 0)

    # Визначаємо id вузлів, які лежать на фінальному шляху (якщо передано sol_path)
    sol_ids = set()
    if sol_path:
        def mark_sol(node, idx):
            if idx < len(sol_path) and tuple(node["state"]) == sol_path[idx]:
                if idx == len(sol_path) - 1:
                    sol_ids.add(node["id"])
                    return True
                for c in node["children"]:
                    if mark_sol(c, idx + 1):
                        sol_ids.add(node["id"])
                        return True
            return False
        mark_sol(snap_root, 0)

    def draw_edges(node):
        x1, y1 = pos[node["id"]][0] * dx, pos[node["id"]][1] * dy
        for c in node["children"]:
            x2, y2 = pos[c["id"]][0] * dx, pos[c["id"]][1] * dy
            on_sol = (node["id"] in sol_ids and c["id"] in sol_ids)
            ds.draw_arrow(
                ax,
                x1,
                y1 - box_h / 2,
                x2,
                y2 + box_h / 2,
                lw=1.35 if on_sol else 0.8,
                color="#000000",
                mutation_scale=8.5,
            )
            draw_edges(c)

    def draw_nodes(node):
        x, y = pos[node["id"]][0] * dx, pos[node["id"]][1] * dy
        r, c = node["state"]
        on_sol = node["id"] in sol_ids
        f_cur = "∞" if node["f"] is None else str(node["f"])
        if node["f"] is not None and node["f"] != node["f_init"]:
            f_str = f"f={node['f_init']}->{f_cur}"
        else:
            f_str = f"f={f_cur}"
        lbl = f"({r},{c})\ng={node['g']}, h={node['h']}\n{f_str}"
        ds.draw_rect_node(
            ax,
            x,
            y,
            box_w,
            box_h,
            lbl,
            facecolor="#FFFFFF",
            edgecolor="#000000",
            lw=1.45 if on_sol else 0.8,
            fontsize=fontsize,
            bold=False,
            rounded=False,
        )
        # Маленька прямокутна мітка f_limit зверху на вузлах, які розгорталися (стиль слайдів 99-101 TA2)
        if node["has_limit"]:
            lim_txt = "∞" if node["f_limit"] is None else str(node["f_limit"])
            ds.draw_rect_node(
                ax,
                x,
                y + box_h / 2 + 0.14,
                0.44,
                0.22,
                lim_txt,
                facecolor="#FFFFFF",
                edgecolor="#000000",
                lw=0.65,
                fontsize=max(6.2, fontsize - 0.8),
                rounded=False,
            )
        for ch in node["children"]:
            draw_nodes(ch)

    draw_edges(snap_root)
    draw_nodes(snap_root)

    xs = [p[0] * dx for p in pos.values()]
    ys = [p[1] * dy for p in pos.values()]
    ax.set_xlim(min(xs) - box_w * 0.65, max(xs) + box_w * 0.65)
    ax.set_ylim(min(ys) - box_h * 0.75, max(ys) + box_h * 0.95)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=9.0, pad=6, fontweight="normal")


def render_phases_strip(snap1: dict, snap2: dict, out_path: Path) -> Path:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 6.2), gridspec_kw={"width_ratios": [1, 1.38]})
    _draw_snapshot_on_ax(ax1, snap1, box_w=1.35, box_h=0.72, dx=1.62, dy=1.28, fontsize=7.0,
                         title="а) Перший відкат у (5,1) при f_limit = 10")
    _draw_snapshot_on_ax(ax2, snap2, box_w=1.35, box_h=0.72, dx=1.62, dy=1.28, fontsize=6.8,
                         title="б) Відкат у (6,3) при f_limit = 12")
    fig.tight_layout(pad=0.8)
    return ds.save_fig(fig, out_path)


def render_final_tree(snap_final: dict, sol_path: list[tuple[int, int]], out_path: Path) -> Path:
    fig, ax = plt.subplots(figsize=(11.8, 14.2))
    _draw_snapshot_on_ax(ax, snap_final, sol_path=sol_path, box_w=1.82, box_h=0.76, dx=2.12, dy=1.24, fontsize=7.0)
    return ds.save_fig(fig, out_path)


def main():
    walls = load_maze_from_docx()
    bfs_path = bfs_shortest(walls, START, GOAL)
    rbfs_path, final_f, stats, snapshots, phase_log = run_rbfs_live(walls, START, GOAL)

    # Повна верифікація
    assert rbfs_path is not None
    assert rbfs_path[0] == START and rbfs_path[-1] == GOAL
    assert len(rbfs_path) == len(bfs_path), f"Неоптимально: {len(rbfs_path)-1} vs BFS {len(bfs_path)-1}"
    assert final_f == len(rbfs_path) - 1
    assert len(set(rbfs_path)) == len(rbfs_path)
    for (r1, c1), (r2, c2) in zip(rbfs_path, rbfs_path[1:]):
        assert abs(r1 - r2) + abs(c1 - c2) == 1
        assert not walls[r2][c2]

    # Перевірка, що всі 3 знімки зафіксовані
    assert set(snapshots.keys()) == {"phase1", "phase2", "final"}

    maze_img = ds.draw_maze(
        walls=walls,
        start=START,
        goal=GOAL,
        path=rbfs_path,
        out_path=WORK_DIR / "out/figures/t04_maze_path.png",
        show_coords=True,
    )
    phases_img = render_phases_strip(snapshots["phase1"], snapshots["phase2"],
                                     WORK_DIR / "out/figures/t04_rbfs_phases.png")
    final_img = render_final_tree(snapshots["final"], rbfs_path,
                                  WORK_DIR / "out/figures/t04_rbfs_final.png")

    print("=== TASK 4 VERIFICATION (Variant 14, RBFS + Manhattan) ===")
    print(f"Start: {START}, Goal: {GOAL}, initial h = {manhattan(START, GOAL)}")
    print(f"Optimal path cost: {len(rbfs_path)-1} (verified == BFS {len(bfs_path)-1})")
    print(f"RBFS expansions: {stats['expands']}, unwinds: {stats['unwinds']}, max active tree nodes: {stats['max_active_nodes']}")
    print("Path:", " -> ".join(f"({r},{c})" for r, c in rbfs_path))
    for pl in phase_log:
        print(" ", pl)
    print("Rendered:", maze_img.name, phases_img.name, final_img.name)

    # Таблиця кроків уздовж фінального шляху (g, h, f)
    path_steps = [
        {"step": i, "state": list(st), "g": i, "h": manhattan(st, GOAL), "f": i + manhattan(st, GOAL)}
        for i, st in enumerate(rbfs_path)
    ]

    out_data = {
        "start": list(START),
        "goal": list(GOAL),
        "initial_h": manhattan(START, GOAL),
        "path": [list(p) for p in rbfs_path],
        "path_steps": path_steps,
        "cost": len(rbfs_path) - 1,
        "bfs_cost": len(bfs_path) - 1,
        "stats": stats,
        "phase_log": phase_log,
        "figures": {
            "maze": str(maze_img),
            "phases": str(phases_img),
            "final": str(final_img),
        },
    }
    (WORK_DIR / "out/sections/task04.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL TASK 4 CHECKS PASSED!")


if __name__ == "__main__":
    main()
