#!/usr/bin/env python3
"""Завдання 9 (Варіант 14):
Побудова червоно-чорного дерева (RB-tree) за алгоритмом CLRS для 12 ключів:
[20, 3, 81, 11, 97, 50, 91, 35, 41, 18, 25, 8]
із перевіркою всіх 5 інваріантів після кожного додавання.
"""
import json
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from common import drawio_style as ds

KEYS = [20, 3, 81, 11, 97, 50, 91, 35, 41, 18, 25, 8]
RED = "R"
BLACK = "B"


class RBNode:
    def __init__(self, key, color=RED):
        self.key = key
        self.color = color
        self.left = None
        self.right = None
        self.parent = None


class RBTree:
    def __init__(self):
        self.NIL = RBNode(None, BLACK)
        self.root = self.NIL

    def left_rotate(self, x):
        y = x.right
        x.right = y.left
        if y.left != self.NIL:
            y.left.parent = x
        y.parent = x.parent
        if x.parent == self.NIL:
            self.root = y
        elif x == x.parent.left:
            x.parent.left = y
        else:
            x.parent.right = y
        y.left = x
        x.parent = y

    def right_rotate(self, y):
        x = y.left
        y.left = x.right
        if x.right != self.NIL:
            x.right.parent = y
        x.parent = y.parent
        if y.parent == self.NIL:
            self.root = x
        elif y == y.parent.right:
            y.parent.right = x
        else:
            y.parent.left = x
        x.right = y
        y.parent = x

    def insert(self, key) -> list[str]:
        log = []
        z = RBNode(key, RED)
        z.left = self.NIL
        z.right = self.NIL

        y = self.NIL
        x = self.root
        while x != self.NIL:
            y = x
            if z.key < x.key:
                x = x.left
            else:
                x = x.right
        z.parent = y
        if y == self.NIL:
            self.root = z
            z.color = BLACK
            log.append(f"Дерево порожнє: {key} стає коренем і перефарбовується у чорний (B).")
            return log
        elif z.key < y.key:
            y.left = z
            side = "лівий"
        else:
            y.right = z
            side = "правий"

        log.append(f"Додаємо червоний вузол {key} (R) як {side} нащадок вузла {y.key} ({y.color}).")

        if y.color == BLACK:
            log.append("Батько чорний: порушень властивостей RB-дерева немає, балансування не потрібне.")
            return log

        # Балансування (fixup)
        while z.parent.color == RED:
            p = z.parent
            g = p.parent
            if p == g.left:
                u = g.right
                if u.color == RED:
                    log.append(
                        f"Випадок 1 (червоний дядько {u.key}): перефарбовуємо батька {p.key} і дядька {u.key} у чорний, "
                        f"дідуся {g.key} у червоний; переходимо до перевірки {g.key}."
                    )
                    p.color = BLACK
                    u.color = BLACK
                    g.color = RED
                    z = g
                else:
                    if z == p.right:
                        log.append(
                            f"Випадок 2 (чорний/NIL дядько, зигзаг LR у вузлі {z.key}): "
                            f"лівий поворот навколо {p.key}."
                        )
                        z = p
                        self.left_rotate(z)
                        p = z.parent
                        g = p.parent
                    log.append(
                        f"Випадок 3 (чорний/NIL дядько, лінія LL): перефарбовуємо {p.key} у чорний, "
                        f"{g.key} у червоний, виконуємо правий поворот навколо {g.key}."
                    )
                    p.color = BLACK
                    g.color = RED
                    self.right_rotate(g)
            else:
                u = g.left
                if u.color == RED:
                    log.append(
                        f"Випадок 1 (червоний дядько {u.key}): перефарбовуємо батька {p.key} і дядька {u.key} у чорний, "
                        f"дідуся {g.key} у червоний; переходимо до перевірки {g.key}."
                    )
                    p.color = BLACK
                    u.color = BLACK
                    g.color = RED
                    z = g
                else:
                    if z == p.left:
                        log.append(
                            f"Випадок 2 (чорний/NIL дядько, зигзаг RL у вузлі {z.key}): "
                            f"правий поворот навколо {p.key}."
                        )
                        z = p
                        self.right_rotate(z)
                        p = z.parent
                        g = p.parent
                    log.append(
                        f"Випадок 3 (чорний/NIL дядько, лінія RR): перефарбовуємо {p.key} у чорний, "
                        f"{g.key} у червоний, виконуємо лівий поворот навколо {g.key}."
                    )
                    p.color = BLACK
                    g.color = RED
                    self.left_rotate(g)

        if self.root.color == RED:
            self.root.color = BLACK
            log.append(f"Корінь {self.root.key} перефарбовується у чорний (B).")
        return log

    def inorder(self) -> list[int]:
        res = []
        def dfs(n):
            if n == self.NIL:
                return
            dfs(n.left)
            res.append(n.key)
            dfs(n.right)
        dfs(self.root)
        return res

    def verify_invariants(self, expected_keys: list[int]) -> int:
        # 1. BST порядок
        assert self.inorder() == sorted(expected_keys), "Порушено властивість BST!"
        # 2. Корінь чорний
        assert self.root == self.NIL or self.root.color == BLACK, "Корінь не чорний!"
        # 3 & 4 & 5: кольори, відсутність R-R, однакова чорна висота
        def check(n):
            if n == self.NIL:
                assert n.color == BLACK
                return 1
            assert n.color in (RED, BLACK)
            if n.color == RED:
                assert n.left.color == BLACK and n.right.color == BLACK, f"Конфлікт R-R у вузлі {n.key}!"
            bh_l = check(n.left)
            bh_r = check(n.right)
            assert bh_l == bh_r, f"Різна чорна висота у вузлі {n.key}: {bh_l} != {bh_r}"
            return bh_l + (1 if n.color == BLACK else 0)
        return check(self.root)

    def snapshot(self) -> dict | None:
        def ser(n):
            if n == self.NIL:
                return None
            return {
                "key": n.key,
                "color": n.color,
                "left": ser(n.left),
                "right": ser(n.right),
            }
        return ser(self.root)


def draw_rb_on_ax(ax, snap: dict, title: str | None = None, radius: float = 0.36, fontsize: float = 8.2):
    """Рендерить RB-дерево в чистому стилі draw.io з чітким розрізненням R/B вузлів."""
    pos = {}
    x_counter = [0.0]

    # Inorder-розкладка гарантує нуль перетинів ребер і чітке розділення лівого/правого піддерев
    def assign_pos(node, depth):
        if node is None:
            return
        assign_pos(node["left"], depth + 1)
        pos[node["key"]] = (x_counter[0], -depth)
        x_counter[0] += 1.0
        assign_pos(node["right"], depth + 1)

    assign_pos(snap, 0)
    dx = 0.92
    dy = 1.15

    def draw_edges(node):
        if node is None:
            return
        x1, y1 = pos[node["key"]][0] * dx, pos[node["key"]][1] * dy
        for child in (node["left"], node["right"]):
            if child is not None:
                x2, y2 = pos[child["key"]][0] * dx, pos[child["key"]][1] * dy
                ax.plot([x1, x2], [y1, y2], color="#000000", linewidth=0.95, zorder=1)
                draw_edges(child)

    def draw_nodes(node):
        if node is None:
            return
        x, y = pos[node["key"]][0] * dx, pos[node["key"]][1] * dy
        is_red = node["color"] == RED
        fc = "#D94336" if is_red else "#2B2B2B"
        ds.draw_circle_node(
            ax, x, y, radius, str(node["key"]),
            facecolor=fc, edgecolor="#000000", textcolor="#FFFFFF",
            lw=1.0, fontsize=fontsize, bold=True,
        )
        draw_nodes(node["left"])
        draw_nodes(node["right"])

    draw_edges(snap)
    draw_nodes(snap)

    xs = [p[0] * dx for p in pos.values()]
    ys = [p[1] * dy for p in pos.values()]
    pad_x = max(1.1, (max(xs) - min(xs)) * 0.14 + 0.7)
    ax.set_xlim(min(xs) - pad_x, max(xs) + pad_x)
    ax.set_ylim(min(ys) - 0.75, max(ys) + 0.75)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=8.6, pad=4, fontweight="normal")


def main():
    tree = RBTree()
    steps = []
    inserted = []

    for idx, k in enumerate(KEYS, 1):
        inserted.append(k)
        actions = tree.insert(k)
        bh = tree.verify_invariants(inserted)
        snap = tree.snapshot()
        steps.append({
            "step": idx,
            "key": k,
            "actions": actions,
            "black_height": bh,
            "tree": snap,
        })

    print("=== TASK 9 VERIFICATION (Variant 14, Red-Black Tree, 12 keys) ===")
    print("Keys:", KEYS)
    for st in steps:
        print(f"  Step {st['step']:2d} (+{st['key']:2d}, bh={st['black_height']}): " + " | ".join(st["actions"]))
    print("Final inorder:", tree.inorder())
    print("Final root:", tree.root.key, tree.root.color)

    # Рендеримо 3 компактні 2x2 панелі для кроків 1..12 + окреме велике фінальне дерево
    fig_paths = {}
    groups = [(1, 4), (5, 8), (9, 12)]
    for g_idx, (a, b) in enumerate(groups, 1):
        fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.2))
        for ax, st in zip(axes.flat, steps[a - 1:b]):
            short_act = "поворот/перефарб." if any("Випадок" in s for s in st["actions"]) else "без поворотів"
            draw_rb_on_ax(
                ax, st["tree"],
                title=f"Крок {st['step']}: +{st['key']} ({short_act})",
                radius=0.35, fontsize=8.0,
            )
        fig.tight_layout(pad=0.7)
        p = ds.save_fig(fig, WORK_DIR / f"out/figures/t09_rb_steps_{a}_{b}.png")
        fig_paths[f"steps_{a}_{b}"] = str(p)

    # Фінальне дерево
    fig_f, ax_f = plt.subplots(figsize=(8.6, 4.8))
    draw_rb_on_ax(ax_f, steps[-1]["tree"], radius=0.38, fontsize=9.2)
    p_final = ds.save_fig(fig_f, WORK_DIR / "out/figures/t09_rb_final.png")
    fig_paths["final"] = str(p_final)
    print("Rendered:", [Path(v).name for v in fig_paths.values()])

    out_data = {
        "keys": KEYS,
        "final_inorder": tree.inorder(),
        "final_root": [tree.root.key, tree.root.color],
        "final_black_height": steps[-1]["black_height"],
        "steps": steps,
        "figures": fig_paths,
    }
    (WORK_DIR / "out/sections/task09.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL TASK 9 CHECKS PASSED!")


if __name__ == "__main__":
    main()
