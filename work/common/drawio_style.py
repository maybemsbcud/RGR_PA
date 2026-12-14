"""Мінімалістичний рендерер діаграм у дефолтному стилі draw.io (PNG 300 dpi).

Принципи:
- Чистий білий фон (#FFFFFF), тонкий чорний контур (#000000), жодних тіней/градієнтів.
- Стандартний санс-шрифт (DejaVu Sans).
- Без «різнокольорових блоків»: кольори використовуються тільки там, де цього вимагає
  конкретна задача (RB-дерево, розфарбування графів, стіни/шлях лабіринту).
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, FancyArrowPatch

FONT_FAMILY = "DejaVu Sans"
plt.rcParams["font.family"] = FONT_FAMILY
plt.rcParams["axes.edgecolor"] = "none"

# Дефолтна стримана палітра (тільки коли кольори потрібні за умовою задачі)
GRAPH_COLORS = {
    0: "#FFFFFF",
    1: "#E8F0FE",  # світло-синій (або C1)
    2: "#FCE8E6",  # світло-червоний (C2)
    3: "#E6F4EA",  # світло-зелений (C3)
    4: "#FEF7E0",  # світло-жовтий (C4)
    5: "#F3E8FD",  # світло-фіолетовий (C5)
}
GRAPH_COLORS_STRONG = {
    1: "#A8C7FA",
    2: "#F6AEA9",
    3: "#A8DAB5",
    4: "#FDE293",
    5: "#D7AEFB",
}


def save_fig(fig, path: Path | str, dpi: int = 300) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.08)
    plt.close(fig)
    return path


def draw_rect_node(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    facecolor: str = "#FFFFFF",
    edgecolor: str = "#000000",
    textcolor: str = "#000000",
    lw: float = 0.9,
    fontsize: float = 8.5,
    bold: bool = False,
    linestyle: str = "-",
    rounded: bool = False,
):
    if rounded:
        patch = FancyBboxPatch(
            (x - w / 2, y - h / 2),
            w,
            h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=lw,
            linestyle=linestyle,
            zorder=3,
        )
    else:
        patch = Rectangle(
            (x - w / 2, y - h / 2),
            w,
            h,
            facecolor=facecolor,
            edgecolor=edgecolor,
            linewidth=lw,
            linestyle=linestyle,
            zorder=3,
        )
    ax.add_patch(patch)
    ax.text(
        x,
        y,
        label,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=textcolor,
        fontweight="bold" if bold else "normal",
        family=FONT_FAMILY,
        zorder=4,
    )


def draw_circle_node(
    ax,
    x: float,
    y: float,
    r: float,
    label: str,
    facecolor: str = "#FFFFFF",
    edgecolor: str = "#000000",
    textcolor: str = "#000000",
    lw: float = 1.0,
    fontsize: float = 9.0,
    bold: bool = False,
):
    patch = Circle(
        (x, y),
        r,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=3,
    )
    ax.add_patch(patch)
    ax.text(
        x,
        y,
        label,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=textcolor,
        fontweight="bold" if bold else "normal",
        family=FONT_FAMILY,
        zorder=4,
    )


def draw_arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    lw: float = 0.85,
    color: str = "#000000",
    linestyle: str = "-",
    mutation_scale: float = 9.0,
    fontsize: float = 7.5,
):
    arrow = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle="-|>",
        mutation_scale=mutation_scale,
        linewidth=lw,
        color=color,
        linestyle=linestyle,
        shrinkA=0,
        shrinkB=0,
        zorder=2,
    )
    ax.add_patch(arrow)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color=color,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8),
            zorder=5,
        )


def draw_maze(
    walls: list[list[bool]],
    start: tuple[int, int],
    goal: tuple[int, int],
    path: list[tuple[int, int]] | None = None,
    out_path: Path | str = "maze.png",
    show_coords: bool = True,
    visited: set[tuple[int, int]] | None = None,
) -> Path:
    """Рендерить лабіринт у чистому draw.io / табличному стилі.
    walls[r][c] == True означає стіну (r=0..H-1 зверху вниз, c=0..W-1 зліва направо).
    Координати клітинок відображаються як (r, c) — 1-індексовані або 0-індексовані за масивом.
    """
    H = len(walls)
    W = len(walls[0])
    fig, ax = plt.subplots(figsize=(6.4, 6.4 * H / W))
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    path_set = set(path) if path else set()
    visited_set = visited or set()

    for r in range(H):
        for c in range(W):
            y = H - 1 - r
            is_wall = walls[r][c]
            if is_wall:
                fc = "#4D4D4D"
            elif (r, c) == start or (r, c) == goal:
                fc = "#D9D9D9"
            elif (r, c) in path_set:
                fc = "#EDEDED"
            elif (r, c) in visited_set:
                fc = "#F7F7F7"
            else:
                fc = "#FFFFFF"
            rect = Rectangle((c, y), 1, 1, facecolor=fc, edgecolor="#000000", linewidth=0.8, zorder=1)
            ax.add_patch(rect)

            if not is_wall and show_coords:
                lbl = f"({r},{c})"
                if (r, c) == start:
                    lbl = f"S\n({r},{c})"
                elif (r, c) == goal:
                    lbl = f"F\n({r},{c})"
                ax.text(
                    c + 0.5,
                    y + 0.5,
                    lbl,
                    ha="center",
                    va="center",
                    fontsize=6.9 if (r, c) in (start, goal) else 6.7,
                    fontweight="bold" if (r, c) in (start, goal) else "normal",
                    color="#000000",
                    bbox=dict(facecolor=fc, edgecolor="none", pad=1.0),
                    zorder=5,
                )

    # Накладаємо лінію шляху під підписами (zorder=3) із маленькими стрілками на межі клітинок
    if path and len(path) >= 2:
        for (r1, c1), (r2, c2) in zip(path, path[1:]):
            x1, y1 = c1 + 0.5, H - 1 - r1 + 0.5
            x2, y2 = c2 + 0.5, H - 1 - r2 + 0.5
            ax.plot([x1, x2], [y1, y2], color="#000000", linewidth=1.4, zorder=3)
            ax.annotate(
                "",
                xy=(x1 + 0.55 * (x2 - x1), y1 + 0.55 * (y2 - y1)),
                xytext=(x1 + 0.45 * (x2 - x1), y1 + 0.45 * (y2 - y1)),
                arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.1, mutation_scale=8),
                zorder=4,
            )

    # Зовнішні підписи осей (номери рядків і стовпців)
    for c in range(W):
        ax.text(c + 0.5, H + 0.25, str(c), ha="center", va="center", fontsize=8, color="#333333")
    for r in range(H):
        ax.text(-0.28, H - 1 - r + 0.5, str(r), ha="center", va="center", fontsize=8, color="#333333")
    ax.set_xlim(-0.55, W + 0.1)
    ax.set_ylim(-0.1, H + 0.5)

    return save_fig(fig, out_path)


def draw_btree_node(
    ax,
    cx: float,
    cy: float,
    keys: list[int],
    cell_w: float = 0.55,
    cell_h: float = 0.42,
    fontsize: float = 8.5,
    highlight_key: int | None = None,
):
    """Малює стандартний багатокомірковий вузол B-дерева в монохромному стилі draw.io."""
    n = len(keys)
    total_w = n * cell_w
    left = cx - total_w / 2
    for i, k in enumerate(keys):
        fc = "#E6E6E6" if (highlight_key is not None and k == highlight_key) else "#FFFFFF"
        rect = Rectangle(
            (left + i * cell_w, cy - cell_h / 2),
            cell_w,
            cell_h,
            facecolor=fc,
            edgecolor="#000000",
            linewidth=0.95,
            zorder=3,
        )
        ax.add_patch(rect)
        ax.text(
            left + (i + 0.5) * cell_w,
            cy,
            str(k),
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold" if (highlight_key is not None and k == highlight_key) else "normal",
            color="#000000",
            zorder=4,
        )
    return left, total_w, cell_h
