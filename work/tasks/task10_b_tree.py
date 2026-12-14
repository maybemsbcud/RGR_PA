#!/usr/bin/env python3
"""Завдання 10 (Варіант 14):
Побудова B-дерева для t = 2 (мін. ключів у не-корені t-1 = 1, макс. 2t-1 = 3, макс. дітей 2t = 4)
для 12 ключів: [20, 3, 81, 11, 97, 50, 91, 35, 41, 18, 25, 8].
Алгоритм CLRS (симетричне розбиття заповненого вузла з 3 ключів навколо медіани при спуску).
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
T = 2


class BNode:
    def __init__(self, leaf=True):
        self.leaf = leaf
        self.keys: list[int] = []
        self.children: list["BNode"] = []


class BTree:
    def __init__(self, t=T):
        self.t = t
        self.root = BNode(leaf=True)

    def split_child(self, parent: BNode, i: int, log: list[str]):
        t = self.t
        full = parent.children[i]
        mid_key = full.keys[t - 1]
        left_keys = list(full.keys[:t - 1])
        right_keys = list(full.keys[t:])

        new_node = BNode(leaf=full.leaf)
        new_node.keys = right_keys
        full.keys = left_keys
        if not full.leaf:
            new_node.children = full.children[t:]
            full.children = full.children[:t]

        parent.children.insert(i + 1, new_node)
        parent.keys.insert(i, mid_key)
        log.append(
            f"Розбиття заповненого вузла ({', '.join(map(str, left_keys + [mid_key] + right_keys))}): "
            f"медіана {mid_key} піднімається вгору, утворюються вузли [{', '.join(map(str, left_keys))}] "
            f"та [{', '.join(map(str, right_keys))}]."
        )

    def insert(self, key: int) -> list[str]:
        log = []
        r = self.root
        if len(r.keys) == 2 * self.t - 1:
            log.append(f"Корінь [{', '.join(map(str, r.keys))}] заповнений (3 ключі = 2t-1), створюємо новий корінь.")
            s = BNode(leaf=False)
            self.root = s
            s.children.append(r)
            self.split_child(s, 0, log)
            self._insert_nonfull(s, key, log)
        else:
            self._insert_nonfull(r, key, log)
        return log

    def _insert_nonfull(self, node: BNode, key: int, log: list[str]):
        i = len(node.keys) - 1
        if node.leaf:
            node.keys.append(key)
            node.keys.sort()
            log.append(f"Вставляємо ключ {key} у листок -> [{', '.join(map(str, node.keys))}].")
        else:
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            if len(node.children[i].keys) == 2 * self.t - 1:
                self.split_child(node, i, log)
                if key > node.keys[i]:
                    i += 1
            self._insert_nonfull(node.children[i], key, log)

    def inorder(self) -> list[int]:
        out = []
        def dfs(n: BNode):
            for idx, k in enumerate(n.keys):
                if not n.leaf:
                    dfs(n.children[idx])
                out.append(k)
            if not n.leaf:
                dfs(n.children[-1])
        dfs(self.root)
        return out

    def verify_invariants(self, expected_keys: list[int]) -> int:
        assert self.inorder() == sorted(expected_keys), "Порушено впорядкованість B-дерева!"
        leaf_depths = set()

        def check(n: BNode, depth: int, lo, hi, is_root: bool):
            assert n.keys == sorted(n.keys) and len(set(n.keys)) == len(n.keys)
            if is_root:
                assert 1 <= len(n.keys) <= 2 * self.t - 1
            else:
                assert self.t - 1 <= len(n.keys) <= 2 * self.t - 1
            for k in n.keys:
                if lo is not None:
                    assert k > lo
                if hi is not None:
                    assert k < hi
            if n.leaf:
                assert len(n.children) == 0
                leaf_depths.add(depth)
            else:
                assert len(n.children) == len(n.keys) + 1
                for idx, ch in enumerate(n.children):
                    ch_lo = lo if idx == 0 else n.keys[idx - 1]
                    ch_hi = hi if idx == len(n.keys) else n.keys[idx]
                    check(ch, depth + 1, ch_lo, ch_hi, False)

        check(self.root, 0, None, None, True)
        assert len(leaf_depths) == 1, f"Листки на різних глибинах: {leaf_depths}"
        return next(iter(leaf_depths))

    def snapshot(self) -> dict:
        def ser(n: BNode):
            return {
                "keys": list(n.keys),
                "children": [ser(c) for c in n.children],
            }
        return ser(self.root)


def draw_btree_on_ax(ax, snap: dict, highlight_key: int | None = None,
                     title: str | None = None, cell_w: float = 0.56, cell_h: float = 0.42,
                     fontsize: float = 8.2):
    """Рендерить B-дерево у монохромному дефолтному стилі draw.io з багатокомірковими вузлами."""
    gap_x = 0.36
    dy = 1.15

    # Обчислюємо ширину кожного піддерева для чистої безперетинної розкладки
    def subtree_width(node):
        own_w = len(node["keys"]) * cell_w
        if not node["children"]:
            return own_w
        ch_ws = [subtree_width(c) for c in node["children"]]
        total_ch = sum(ch_ws) + gap_x * (len(ch_ws) - 1)
        return max(own_w, total_ch)

    coords = {}

    def layout(node, left_x, depth):
        sw = subtree_width(node)
        cx = left_x + sw / 2
        cy = -depth * dy
        coords[id(node)] = (cx, cy, len(node["keys"]) * cell_w)
        if node["children"]:
            ch_ws = [subtree_width(c) for c in node["children"]]
            total_ch = sum(ch_ws) + gap_x * (len(ch_ws) - 1)
            cur_x = cx - total_ch / 2
            for ch, cw in zip(node["children"], ch_ws):
                layout(ch, cur_x, depth + 1)
                cur_x += cw + gap_x

    layout(snap, 0.0, 0)

    def draw_edges(node):
        cx, cy, tot_w = coords[id(node)]
        n_keys = len(node["keys"])
        left = cx - tot_w / 2
        for idx, ch in enumerate(node["children"]):
            # Точка виходу ребра точно на межі між комірками (як у класичному B-дереві)
            px = left + idx * cell_w
            py = cy - cell_h / 2
            chx, chy, _ = coords[id(ch)]
            ds.draw_arrow(ax, px, py, chx, chy + cell_h / 2, lw=0.85, mutation_scale=7.5)
            draw_edges(ch)

    def draw_nodes(node):
        cx, cy, _ = coords[id(node)]
        ds.draw_btree_node(
            ax, cx, cy, node["keys"],
            cell_w=cell_w, cell_h=cell_h, fontsize=fontsize,
            highlight_key=highlight_key,
        )
        for ch in node["children"]:
            draw_nodes(ch)

    draw_edges(snap)
    draw_nodes(snap)

    all_left = [c[0] - c[2] / 2 for c in coords.values()]
    all_right = [c[0] + c[2] / 2 for c in coords.values()]
    all_y = [c[1] for c in coords.values()]
    span_x = max(all_right) - min(all_left)
    pad_x = max(0.65, span_x * 0.08)
    ax.set_xlim(min(all_left) - pad_x, max(all_right) + pad_x)
    ax.set_ylim(min(all_y) - cell_h * 1.1, max(all_y) + cell_h * 1.1)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=8.4, pad=4, fontweight="normal")


def main():
    bt = BTree(t=T)
    steps = []
    inserted = []

    for idx, k in enumerate(KEYS, 1):
        inserted.append(k)
        actions = bt.insert(k)
        depth = bt.verify_invariants(inserted)
        snap = bt.snapshot()
        steps.append({
            "step": idx,
            "key": k,
            "actions": actions,
            "height": depth + 1,
            "has_split": any("Розбиття" in a for a in actions),
            "tree": snap,
        })

    print(f"=== TASK 10 VERIFICATION (Variant 14, B-tree t={T}, 12 keys) ===")
    print("Keys:", KEYS)
    for st in steps:
        print(f"  Step {st['step']:2d} (+{st['key']:2d}, h={st['height']}): " + " | ".join(st["actions"]))
    print("Final inorder:", bt.inorder())
    print("Final root keys:", bt.root.keys)

    # 3 компактні панелі 2x2 для кроків 1..12 + окреме фінальне дерево
    fig_paths = {}
    for g_idx, (a, b) in enumerate([(1, 4), (5, 8), (9, 12)], 1):
        fig, axes = plt.subplots(2, 2, figsize=(10.6, 5.8))
        for ax, st in zip(axes.flat, steps[a - 1:b]):
            tag = "розбиття" if st["has_split"] else "вставка"
            draw_btree_on_ax(
                ax, st["tree"], highlight_key=st["key"],
                title=f"Крок {st['step']}: +{st['key']} ({tag})",
                cell_w=0.56, cell_h=0.42, fontsize=8.0,
            )
        fig.tight_layout(pad=0.6)
        p = ds.save_fig(fig, WORK_DIR / f"out/figures/t10_btree_steps_{a}_{b}.png")
        fig_paths[f"steps_{a}_{b}"] = str(p)

    fig_f, ax_f = plt.subplots(figsize=(9.2, 4.0))
    draw_btree_on_ax(ax_f, steps[-1]["tree"], highlight_key=None, cell_w=0.62, cell_h=0.45, fontsize=9.2)
    p_final = ds.save_fig(fig_f, WORK_DIR / "out/figures/t10_btree_final.png")
    fig_paths["final"] = str(p_final)
    print("Rendered:", [Path(v).name for v in fig_paths.values()])

    out_data = {
        "t": T,
        "keys": KEYS,
        "final_inorder": bt.inorder(),
        "final_root": bt.root.keys,
        "final_height": steps[-1]["height"],
        "steps": steps,
        "figures": fig_paths,
    }
    (WORK_DIR / "out/sections/task10.json").write_text(json.dumps(out_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("ALL TASK 10 CHECKS PASSED!")


if __name__ == "__main__":
    main()
