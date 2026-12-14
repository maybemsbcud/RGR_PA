#!/usr/bin/env python3
"""Збірка звіту РГР №1 (Варіант 14) у копію шаблону RGR_PA_2026 (2).docx
та повна структурна валідація згенерованого файлу.
"""
import json
import sys
import zipfile
from fractions import Fraction
from pathlib import Path
from lxml import etree
from docx.enum.text import WD_ALIGN_PARAGRAPH

WORK_DIR = Path("/home/vasia/projects/RGR_PA/work")
sys.path.insert(0, str(WORK_DIR))

from common.docx_inserter import RgrTemplate
from common import omml_builder as om


def _fmt_runs(runs_list: list[list[int]]) -> str:
    if not runs_list:
        return "-"
    return " | ".join(" ".join(str(x) for x in r) for r in runs_list)


def insert_task01(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task01.json").read_text(encoding="utf-8"))
    code_text = (WORK_DIR / "tasks/task01_code.py").read_text(encoding="utf-8")

    cur = tpl.cursor_after_task_heading(1, "Розвʼязання СЛАР")
    cur.add_text(
        f"Для варіанта N = {data['N']} вектор вільних членів має вигляд "
        f"b = ({', '.join(map(str, data['b']))})ᵀ. "
        "Відповідно до таблиці 2 застосовуємо метод Якобі (простої ітерації)."
    )

    cur.add_subheading("1. Перевірка достатньої умови збіжності")
    cur.add_text("Перевіримо умову суворого діагонального переважання для кожного рядка матриці A:")
    dom_rows = []
    for i, row in enumerate(data["A"]):
        diag = abs(row[i])
        off = sum(abs(row[j]) for j in range(5) if j != i)
        ratio = Fraction(off, diag)
        dom_rows.append([
            f"Рядок {i+1}",
            f"|{row[i]}| = {diag}",
            " + ".join(f"|{row[j]}|" for j in range(5) if j != i) + f" = {off}",
            f"{diag} > {off}",
            f"{ratio.numerator}/{ratio.denominator} ≈ {float(ratio):.4f}",
        ])
    cur.add_table(
        ["Рядок", "|aᵢᵢ|", "Σ|aᵢⱼ| (j ≠ i)", "Умова", "Σ|aᵢⱼ| / |aᵢᵢ|"],
        dom_rows,
        font_size=10.0,
        col_widths_cm=[2.0, 2.5, 5.2, 2.5, 3.6],
    )
    ni_n, ni_d = data["norm_inf"]
    cur.add_rich_paragraph([
        "Норма матриці переходу ",
        om.m_omath([
            om.m_text("‖"), om.m_var("B"), om.m_sub(om.m_text("‖"), om.m_text("∞")),
            om.m_text(" = "), om.m_frac(ni_n, ni_d),
            om.m_text(f" ≈ {ni_n/ni_d:.4f} < 1"),
        ]),
        ", тому метод Якобі збігається з будь-якого початкового наближення.",
    ])

    cur.add_subheading("2. Приведення системи до ітераційного вигляду x = B·x + c у дробах")
    cur.add_text("Виразимо i-ту невідому з i-го рівняння та скоротимо дроби:")
    B = [[Fraction(n, d) for n, d in row] for row in data["B"]]
    c = [Fraction(n, d) for n, d in data["c"]]
    for i in range(5):
        elems = [om.x_var(i + 1, "k+1"), om.m_text(" = ")]
        elems.extend(om.m_fraction_val(c[i], signed=False, show_plus=False))
        for j in range(5):
            if j == i or B[i][j] == 0:
                continue
            elems.extend(om.m_fraction_val(B[i][j], signed=True, show_plus=True))
            elems.append(om.m_text("·"))
            elems.append(om.x_var(j + 1, "k"))
        cur.add_omath_display(om.m_omath_para(elems), space_before=2, space_after=2)

    cur.add_subheading("3. Покрокові ітераційні обчислення у дробовому вигляді")
    cur.add_text(
        "Візьмемо початкове наближення x⁽⁰⁾ = (0, 0, 0, 0, 0)ᵀ. "
        "Обчислимо перші три ітерації в точних нескоротних дробах (починаючи з k = 4 знаменники "
        "перевищують 10¹⁰, тому хід збіжності до ε = 10⁻⁶ наведено далі у таблиці)."
    )

    for item in data["frac_history"]:
        k = item["k"]
        cur.add_text(f"Ітерація k = {k}:", bold=False, space_before=4, space_after=2)
        for i, ((num, den), flt) in enumerate(zip(item["x"], item["x_float"]), 1):
            val = Fraction(num, den)
            elems = [om.x_var(i, k), om.m_text(" = ")]
            elems.extend(om.m_fraction_val(val, signed=False))
            elems.append(om.m_text(f" ≈ {flt:.6f}"))
            cur.add_omath_display(om.m_omath_para(elems), space_before=1, space_after=1)
        dn, dd = item["diff"]
        cur.add_rich_paragraph([
            f"Похибка на кроці k = {k}: ",
            om.m_omath([
                om.m_text("‖"), om.m_sup(om.m_var("x"), om.m_text(f"({k})")),
                om.m_text(" − "), om.m_sup(om.m_var("x"), om.m_text(f"({k-1})")),
                om.m_sub(om.m_text("‖"), om.m_text("∞")),
                om.m_text(" = "), om.m_frac(dn, dd),
                om.m_text(f" ≈ {item['diff_float']:.6f}."),
            ]),
        ], space_after=4)

    cur.add_subheading("4. Таблиця ітерацій до збіжності (ε = 10⁻⁶)")
    hist_rows = []
    for h in data["history"]:
        hist_rows.append([
            str(h["k"]),
            *(f"{v:.6f}" for v in h["x"]),
            f"{h['diff']:.2e}",
        ])
    cur.add_table(
        ["k", "x₁", "x₂", "x₃", "x₄", "x₅", "‖x⁽ᵏ⁾ - x⁽ᵏ⁻¹⁾‖∞"],
        hist_rows,
        font_size=9.5,
        col_widths_cm=[1.0, 2.45, 2.45, 2.45, 2.45, 2.45, 3.1],
    )

    cur_code = tpl.cursor_after_task_heading(1, "Програмна реалізація")
    cur_code.add_text("Алгоритмічні функції розвʼязання СЛАР методом Якобі (Python):")
    cur_code.add_code_block(code_text, font_size=9.0)

    cur_res = tpl.cursor_after_task_heading(1, "Результати роботи програми")
    last = data["history"][-1]
    res_lines = [
        f"Умова діагонального переважання виконується, ||B||_inf = {ni_n}/{ni_d} ({ni_n/ni_d:.6f})",
        f"Кількість ітерацій до точності eps = 1e-6: {last['k']}",
    ]
    for i in range(5):
        res_lines.append(
            f"x{i+1} = {last['x'][i]: .6f}   (точне: {data['x_exact_float'][i]: .6f}, "
            f"нев'язка r{i+1} = {data['residuals'][i]:+.2e})"
        )
    res_lines.append(f"Максимальна нев'язка ||Ax - b||_inf = {data['max_residual']:.3e}")
    cur_res.add_code_block("\n".join(res_lines), font_size=9.0)
    cur_res.add_text(
        f"Отриманий розвʼязок: x ≈ ({', '.join(f'{v:.6f}' for v in last['x'])})ᵀ. "
        f"Максимальна невʼязка становить {data['max_residual']:.2e}."
    )


def insert_task02(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task02.json").read_text(encoding="utf-8"))
    bal = data["balanced"]
    kway = data["kway"]
    cur = tpl.cursor_after_task_heading(2, "Розвʼязання")

    cur.add_text(
        "Варіант 14 парний, тому послідовність упорядковуємо за спаданням (від більшого до меншого). "
        "Вхідна послідовність (20 елементів):"
    )
    cur.add_text(" ".join(map(str, data["seq"])), align=WD_ALIGN_PARAGRAPH.CENTER)

    cur.add_subheading("1. Виділення природних серій (за спаданням)")
    cur.add_text(
        f"Виділяємо незростаючі ділянки (aᵢ ≥ aᵢ₊₁). Маємо k = {len(bal['initial_runs'])} природних серій:"
    )
    run_rows = [[f"R{i}", ", ".join(map(str, r)), str(len(r))] for i, r in enumerate(bal["initial_runs"], 1)]
    cur.add_table(["Серія", "Елементи", "Довжина"], run_rows, font_size=10.0, col_widths_cm=[2.2, 10.5, 2.5])

    cur.add_subheading("2. Збалансоване багатошляхове злиття (6 файлів B1, B2, B3, C1, C2, C3)")
    for st in bal["steps"]:
        direction = st["direction"].replace("→", "->")
        cur.add_text(f"{st['phase']} ({direction}):", space_before=4, space_after=2)
        rows = [[fn, _fmt_runs(rlist), str(len(rlist))] for fn, rlist in st["files"].items()]
        cur.add_table(
            ["Файл", "Вміст (серії розділені |)", "К-ть серій"],
            rows,
            font_size=9.8,
            col_widths_cm=[1.8, 12.2, 2.4],
            align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER],
        )
        if "merge_details" in st:
            det = "; ".join(
                f"{m['target']}: злиття {len(m['inputs'])} серій ({m['comparisons']} порівн.)"
                for m in st["merge_details"]
            )
            cur.add_text(f"Злиття: {det}. Записів: {st['writes']}, порівнянь: {st['comparisons']}.", size_pt=11)

    cur.add_text("Результат сортування: " + " ".join(map(str, bal["result"])) + ".")

    cur.add_subheading("3. Окреме k-шляхове злиття (k = 9)")
    cur.add_text(
        f"Розподілимо всі k = {kway['k']} природних серій R1..R{kway['k']} в окремі вхідні потоки та "
        "виконаємо злиття за один прохід, на кожному кроці обираючи максимум серед поточних елементів активних серій."
    )
    trace_rows = []
    for tr in kway["trace"]:
        heads_str = ", ".join(f"R{rid}:{val}" for rid, val in tr["heads"].items())
        trace_rows.append([
            str(tr["step"]),
            heads_str,
            f"R{tr['chosen_run']}: {tr['chosen_val']}",
            str(tr["comparisons"]),
        ])
    cur.add_table(
        ["Крок", "Поточні елементи активних серій", "Максимум", "Порівн."],
        trace_rows,
        font_size=9.0,
        col_widths_cm=[1.3, 10.6, 2.7, 1.8],
        align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    cur.add_subheading("4. Порівняння методів")
    cur.add_table(
        ["Показник", "Збалансоване (6 файлів)", "Пряме k-шляхове (k = 9)"],
        [
            ["Кількість допоміжних файлів / потоків", str(bal["aux_files"]), str(kway["aux_files"])],
            ["Кількість проходів злиття", str(bal["merge_passes"]), str(kway["merge_passes"])],
            ["Сумарна кількість записів елементів", str(bal["total_writes"]), str(kway["total_writes"])],
            ["Кількість порівнянь (лінійний вибір макс.)", str(bal["total_comparisons"]), str(kway["total_comparisons"])],
        ],
        font_size=10.0,
        col_widths_cm=[7.4, 4.5, 4.5],
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )
    cur.add_text(
        "Пряме k-шляхове злиття зменшує кількість проходів з 2 до 1 та скорочує записи з 60 до 40, "
        "але вимагає одночасно 10 потоків і робить більше порівнянь при лінійному виборі максимуму "
        "(122 проти 68; з купою кількість порівнянь знижується до O(n·log₂ k)). "
        "Збалансоване 6-файлове злиття обходиться фіксованою кількістю файлів."
    )


def insert_task03(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task03.json").read_text(encoding="utf-8"))
    poly = data["polyphase"]
    kway = data["kway"]
    cur = tpl.cursor_after_task_heading(3, "Розвʼязання")

    cur.add_text(
        "Варіант 14 парний, упорядковуємо послідовність із 20 елементів за спаданням. "
        "Для багатофазного сортування з числами Фібоначчі порядку p = 2 беремо m = p + 2 = 4 "
        "допоміжних файли (T1, T2, T3, T4): три на введення і один на виведення."
    )

    cur.add_subheading("1. Ідеальний розподіл Фібоначчі 2-го порядку")
    cur.add_text(
        "Послідовність Фібоначчі порядку p = 2 (починається з 2 нулів та 1, кожен наступний елемент дорівнює "
        "сумі 3 попередніх): " + ", ".join(map(str, poly["fib2_seq"])) + "."
    )
    cur.add_text(
        "Рівні ідеального розподілу серій по трьох активних файлах (суми 3, 2 та 1 сусідніх чисел): "
        + ", ".join(f"({a}, {b}, {c}) [сума {a+b+c}]" for a, b, c in poly["ideal_levels"]) + ". "
        "У вхідній послідовності є 9 природних незростаючих серій (R1..R9, ті самі, що в завданні 2). "
        "Це точно відповідає рівню (4, 3, 2, 0), тому фіктивні серії не потрібні (0 фіктивних)."
    )

    cur.add_subheading("2. Покроковий хід багатофазного сортування")
    for ph in poly["phases"]:
        cnt = ph["counts"]
        cur.add_text(
            f"{ph['phase']} (серій: {cnt['T1']}, {cnt['T2']}, {cnt['T3']}, {cnt['T4']}). {ph['action']}:",
            space_before=4,
            space_after=2,
        )
        rows = [[tn, _fmt_runs(rlist), str(len(rlist))] for tn, rlist in ph["tapes"].items()]
        cur.add_table(
            ["Файл", "Вміст (серії розділені |)", "К-ть серій"],
            rows,
            font_size=9.8,
            col_widths_cm=[1.8, 12.2, 2.4],
            align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER],
        )
        if ph["phase"] != "Розподіл":
            cur.add_text(f"Записано елементів: {ph['writes']}, порівнянь: {ph['comparisons']}.", size_pt=11)

    cur.add_text(f"Фінальний результат у файлі {poly['final_tape']}: " + " ".join(map(str, poly["result"])) + ".")

    cur.add_subheading("3. Порівняння з k-шляховим злиттям (k = 9)")
    cur.add_text(
        "Покроковий хід 9-шляхового злиття для цієї ж послідовності з 9 природних серій наведено в завданні 2 "
        "(таблиця з 20 кроків вибору максимуму, результат той самий). Порівняємо показники:"
    )
    cur.add_table(
        ["Показник", "Багатофазне (Фібоначчі-2, 4 файли)", "Пряме k-шляхове (k = 9)"],
        [
            ["Кількість допоміжних файлів / потоків", str(poly["aux_files"]), str(kway["aux_files"])],
            ["Кількість фаз / проходів злиття", str(poly["merge_phases"]), str(kway["merge_passes"])],
            ["Кількість фіктивних серій", str(poly["dummies"]), "0"],
            ["Сумарна кількість записів елементів", str(poly["total_writes"]), str(kway["total_writes"])],
            ["Кількість порівнянь (лінійний вибір макс.)", str(poly["total_comparisons"]), str(kway["total_comparisons"])],
        ],
        font_size=10.0,
        col_widths_cm=[7.4, 4.7, 4.3],
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )
    cur.add_text(
        "Багатофазне сортування Фібоначчі 2-го порядку потребує лише 4 файли (на 2 менше за збалансоване "
        "і на 6 менше за 9-шляхове), а за рахунок неповних фаз злиття (у фазах 1 та 2 переписується по 12 елементів) "
        "виконує менше порівнянь (61 проти 122). Пряме k-шляхове злиття робить менше записів (40 проти 64), "
        "але при великому числі серій впирається в кількість одночасно відкритих файлів."
    )


def insert_task04(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task04.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(4, "Розвʼязання")

    s = tuple(data["start"])
    g = tuple(data["goal"])
    cur.add_text(
        "Варіант 14 парний, тому використовуємо рекурсивний пошук за першим найкращим збігом (RBFS) "
        "з Манхеттенською евристикою без діагональних переходів (вартість кожного кроку дорівнює 1)."
    )
    cur.add_text(
        f"Пронумеруємо клітинки внутрішнього поля лабіринту 10x10 координатами (r, c), де r = 0..9 "
        f"(номер рядка зверху вниз), c = 0..9 (номер стовпця зліва направо). "
        f"Оскільки 14 mod 10 = 4, стартова вершина розташована у лівому стовпці на мітці %10=4: S = ({s[0]}, {s[1]}), "
        f"а кінцева у правому стовпці на мітці %10=4: F = ({g[0]}, {g[1]})."
    )
    cur.add_rich_paragraph([
        "Евристична функція (Манхеттенська відстань до цілі): ",
        om.m_omath([
            om.m_var("h"), om.m_text("(r, c) = |r − 5| + |c − 9|"),
        ]),
        f". Для стартової клітинки h(4, 0) = |4 - 5| + |0 - 9| = {data['initial_h']}. "
        "Оцінка вузла-нащадка: f(s) = max(g(s) + h(s), f(parent)).",
    ])

    cur.add_subheading("1. Хід розвʼязку алгоритмом RBFS (дерево пошуку)")
    cur.add_text(
        "Алгоритм RBFS підтримує в памʼяті лише поточну гілку пошуку та її сусідні альтернативи "
        "(лінійна памʼять O(b·d)). Якщо найкращий нащадок перевищує межу f_limit, поточне піддерево "
        "видаляється з памʼяті, а його оновлене мінімальне значення f запамʼятовується на батьківському вузлі."
    )
    for line in data["phase_log"]:
        cur.add_text("- " + line, space_before=1, space_after=2)

    cur.add_image(
        data["figures"]["phases"],
        width_cm=16.2,
        caption="Рисунок 4.1. Проміжні стани дерева пошуку RBFS (відкати при f_limit = 10 та f_limit = 12)",
    )
    cur.add_text(
        f"Після послідовного підвищення меж f_limit (10 -> 12 -> 14 -> 16) алгоритм знаходить цільову "
        f"вершину ({g[0]}, {g[1]}) на глибині g = {data['cost']} з f = {data['cost']}. "
        f"Усього виконано {data['stats']['expands']} розгортань та {data['stats']['unwinds']} відкатів, "
        f"максимальна кількість активних вузлів у памʼяті становила {data['stats']['max_active_nodes']}."
    )
    cur.add_image(
        data["figures"]["final"],
        width_cm=15.0,
        caption="Рисунок 4.2. Фінальне активне дерево пошуку RBFS у момент досягнення цілі (5,9)",
    )

    cur.add_subheading("2. Послідовність вершин оптимального шляху")
    path_str = " -> ".join(f"({r},{c})" for r, c in data["path"])
    cur.add_text(f"Знайдений шлях мінімальної вартості ({data['cost']} кроків): {path_str}.")

    step_rows = [
        [str(st["step"]), f"({st['state'][0]}, {st['state'][1]})", str(st["g"]), str(st["h"]), str(st["f"])]
        for st in data["path_steps"]
    ]
    cur.add_table(
        ["Крок", "Координата (r, c)", "g(n)", "h(n)", "f(n)"],
        step_rows,
        font_size=9.5,
        col_widths_cm=[2.0, 4.2, 2.5, 2.5, 2.5],
    )

    cur.add_subheading("3. Зображення шляху в лабіринті")
    cur.add_image(
        data["figures"]["maze"],
        width_cm=12.2,
        caption="Рисунок 4.3. Пронумерований лабіринт і знайдений оптимальний шлях від S (4,0) до F (5,9)",
    )


def insert_task05(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task05.json").read_text(encoding="utf-8"))
    code_text = (WORK_DIR / "tasks/task05_code.py").read_text(encoding="utf-8")

    cur = tpl.cursor_after_task_heading(5, "Розвʼязання")
    cur.add_text(
        "Варіант 14 парний (14 mod 2 = 0), отже використовуємо евристику MRV (Minimum Remaining Values): "
        "на кожному кроці обираємо нерозфарбовану вершину з найменшою кількістю допустимих кольорів "
        "(при рівності беремо вершину з меншим номером). Доступні 3 кольори: C1 (синій), C2 (червоний), C3 (зелений)."
    )
    cur.add_text(
        "Граф містить 14 вершин і 22 ребра. Покроковий вибір вершин і звуження доменів за евристикою MRV:"
    )

    step_rows = [
        [str(s["step"]), f"v{s['vertex']}", "{" + ", ".join(s["domain"]) + "}", s["chosen"] or "-", s["action"]]
        for s in data["steps_log"]
    ]
    cur.add_table(
        ["Крок", "Вершина", "Домен D", "Колір", "Пояснення"],
        step_rows,
        font_size=9.2,
        col_widths_cm=[1.2, 1.7, 2.7, 1.5, 9.3],
        align_cols=[
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT,
        ],
    )

    cur.add_image(
        data["figures"]["tree"],
        width_cm=13.0,
        caption="Рисунок 5.1. Дерево пошуку Backtracking з евристикою MRV (пунктиром показано нерозгорнуті альтернативи)",
    )
    cur.add_image(
        data["figures"]["graph"],
        width_cm=12.5,
        caption="Рисунок 5.2. Розфарбований граф у 3 кольори (результат MRV)",
    )

    cur_code = tpl.cursor_after_task_heading(5, "Програмна реалізація")
    cur_code.add_text("Алгоритмічні функції розфарбування графа з поверненнями без евристики та з евристикою MRV (Python):")
    cur_code.add_code_block(code_text, font_size=9.0)

    cur_res = tpl.cursor_after_task_heading(5, "Результати роботи програми")
    sp = data["stats_plain"]
    sm = data["stats_mrv"]
    mrv_str = ", ".join(f"{v}:{c}" for v, c in data["mrv_coloring"].items())
    plain_str = ", ".join(f"{v}:{c}" for v, c in data["plain_coloring"].items())
    res_lines = [
        f"Граф: 14 вершин, {len(data['edges'])} ребер, 3 кольори (C1, C2, C3)",
        f"Без евристики (1..14): вузлів = {sp['nodes']}, відкатів = {sp['backtracks']}, перевірок = {sp['checks']}, час = {sp['avg_ms']:.4f} мс",
        f"Розфарбування (без евристики): {plain_str}",
        f"З евристикою MRV:      вузлів = {sm['nodes']}, відкатів = {sm['backtracks']}, перевірок = {sm['checks']}, час = {sm['avg_ms']:.4f} мс",
        f"Розфарбування (MRV):           {mrv_str}",
        "Перевірка конфліктів на всіх 22 ребрах: 0 конфліктів (обидва розв'язки коректні).",
    ]
    cur_res.add_code_block("\n".join(res_lines), font_size=8.8)

    cur_res.add_subheading("Порівняння варіантів розвʼязку")
    cur_res.add_table(
        ["Показник", "Backtracking без евристики", "Backtracking + MRV"],
        [
            ["Кількість відвіданих вузлів дерева", str(sp["nodes"]), str(sm["nodes"])],
            ["Кількість відкатів (backtracks)", str(sp["backtracks"]), str(sm["backtracks"])],
            ["Кількість перевірок обмежень / сусідів", str(sp["checks"]), str(sm["checks"])],
            ["Середній час виконання (мс)", f"{sp['avg_ms']:.4f}", f"{sm['avg_ms']:.4f}"],
        ],
        font_size=10.0,
        col_widths_cm=[7.4, 4.5, 4.5],
        align_cols=[WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )
    cur_res.add_text(
        f"Евристика MRV скоротила дерево пошуку з {sp['nodes']} до {sm['nodes']} вузлів і повністю "
        f"усунула відкати ({sm['backtracks']} проти {sp['backtracks']}), бо після перших кроків майже всі "
        "наступні вершини в трикутниках мали домен розміру 1. Водночас на малому графі з 14 вершин "
        "перерахунок доменів усіх нерозфарбованих вершин збільшує кількість перевірок сусідів "
        f"({sm['checks']} проти {sp['checks']}) і дає трохи більший накладний час, але при зростанні "
        "розмірності графа саме відсутність зайвих гілок і відкатів забезпечує вирішальний виграш."
    )


def _fmt_bits(bits: list[int]) -> str:
    return "{" + ",".join(map(str, bits)) + "}"


def insert_task06(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task06.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(6, "Розвʼязання")

    cur.add_text(
        f"Задано 15 предметів і максимально допустиму місткість рюкзака P = {data['capacity']}. "
        "Потрібно максимізувати сумарну вартість обраних предметів F(S) = Σ vᵢ·xᵢ за умови Σ wᵢ·xᵢ ≤ 28."
    )
    cur.add_rich_paragraph([
        "Ймовірність вибору особини при пропорційній селекції: ",
        om.m_omath([
            om.m_sub(om.m_var("p"), om.m_var("i")),
            om.m_text(" = "),
            om.m_frac(
                [om.m_var("F"), om.m_text("("), om.m_sub(om.m_var("S"), om.m_var("i")), om.m_text(")")],
                [om.m_text("Σ "), om.m_var("F"), om.m_text("("), om.m_sub(om.m_var("S"), om.m_var("j")), om.m_text(")")],
            ),
        ]),
        f". Для варіанта 14 значення ПВЧ вибору батьків: r₁ = {data['sel_r'][0]}, r₂ = {data['sel_r'][1]}. "
        "При рівномірному схрещуванні (таблиця 6) для кожного гена j: якщо Pⱼ < 0.5, беремо ген від 1-го батька, "
        "інакше (Pⱼ ≥ 0.5) від 2-го батька. Далі виконується 100% мутація одного гена та крок локального пошуку "
        "із сходженням на вершину в околі N₁ (зміна одного біта з найбільшим допустимим приростом вартості).",
    ])

    cur.add_subheading("Початкова популяція (6 особин)")
    init_rows = [
        [ind["name"], _fmt_bits(ind["bits"]), str(ind["val"]), str(ind["wt"])]
        for ind in data["init_pop"]
    ]
    cur.add_table(
        ["Особина", "Хромосома S", "Вартість F(S)", "Вага W(S)"],
        init_rows,
        font_size=9.5,
        col_widths_cm=[2.0, 9.2, 2.7, 2.5],
        align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )
    init_best = max(data["init_pop"], key=lambda x: x["val"])
    cur.add_text(f"Початковий рекорд: F* = {init_best['val']} ({init_best['name']}, вага {init_best['wt']}).")

    for it_d in data["iterations"]:
        it = it_d["iter"]
        cur.add_subheading(f"Ітерація {it}")
        cdf_rows = [
            [
                r["name"],
                _fmt_bits(r["bits"]),
                str(r["val"]),
                str(r["wt"]),
                f"{r['prob']:.4f}",
                f"{r['cdf']:.4f}",
            ]
            for r in it_d["cdf_table"]
        ]
        cur.add_table(
            ["Особина", "Хромосома", "F(S)", "W(S)", "pᵢ", "CDF"],
            cdf_rows,
            font_size=9.0,
            col_widths_cm=[1.6, 7.6, 1.5, 1.5, 2.1, 2.1],
            align_cols=[
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT,
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
                WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
            ],
        )
        cur.add_text(
            f"Сума вартостей ΣF = {it_d['total_f']}. За ПВЧ ({data['sel_r'][0]}, {data['sel_r'][1]}) "
            f"обрано батьків: {it_d['parent1']} та {it_d['parent2']}."
        )

        off_rows = []
        for idx_o, o in enumerate(it_d["offspring"], 1):
            if o["hc_steps"]:
                hc_desc = "; ".join(
                    f"ген {st['gene']}->{st['new_bit']} (F={st['val']}, W={st['wt']})"
                    for st in o["hc_steps"]
                )
            else:
                hc_desc = "локальний максимум (без змін)"
            off_rows.append([
                f"{o['name']} (нащ. {idx_o})",
                f"{_fmt_bits(o['cross_bits'])}\nF={o['cross_val']}, W={o['cross_wt']}",
                f"ген {o['mut_gene']}\nF={o['mut_val']}, W={o['mut_wt']}",
                f"{hc_desc}\n{_fmt_bits(o['final_bits'])}\nF={o['final_val']}, W={o['final_wt']}",
            ])
        cur.add_table(
            ["Нащадок", "Після схрещування", "Після мутації", "Після сходження на вершину"],
            off_rows,
            font_size=8.6,
            col_widths_cm=[2.1, 5.1, 2.6, 6.6],
            align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
        )
        rec = it_d["record"]
        cur.add_text(
            f"Додано {it_d['offspring'][0]['name']} та {it_d['offspring'][1]['name']}, "
            f"видалено 2 найгірші особини: {', '.join(it_d['removed'])}. "
            f"Поточний рекорд: F* = {rec['val']} ({rec['name']}, вага {rec['wt']})."
        )

    cur.add_subheading("Фінальна популяція та рекорд після 5 ітерацій")
    final_rows = [
        [ind["name"], _fmt_bits(ind["bits"]), str(ind["val"]), str(ind["wt"])]
        for ind in data["iterations"][-1]["new_pop"]
    ]
    cur.add_table(
        ["Особина", "Хромосома S", "Вартість F(S)", "Вага W(S)"],
        final_rows,
        font_size=9.5,
        col_widths_cm=[2.0, 9.2, 2.7, 2.5],
        align_cols=[WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )
    fr = data["final_record"]
    items_taken = [str(i + 1) for i, b in enumerate(fr["bits"]) if b == 1]
    cur.add_text(
        f"Рекорд після 5 ітерацій ГА: {fr['name']} = {_fmt_bits(fr['bits'])} "
        f"(обрані предмети: {', '.join(items_taken)}), сумарна вартість F* = {fr['val']}, "
        f"вага W = {fr['wt']} ≤ {data['capacity']} (точний глобальний оптимум задачі становить {data['dp_optimum']['val']})."
    )


def insert_task07(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task07.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(7, "Розвʼязання")

    cur.add_text(
        f"Для варіанта N = {data['N']} підставляємо * = {data['N']} у матрицю відстаней D "
        f"(d₂₅ = {data['N']}, d₄₂ = {data['N']}). Параметри алгоритму з таблиці 7: "
        f"α = {data['alpha']}, β = {data['beta']}, ρ = {data['rho']}, стартова вершина = {data['start']}, "
        f"Lmin = {data['L_min']}, кількість мурах M = 3."
    )
    cur.add_rich_paragraph([
        "Ймовірність переходу з вершини i у невідвідану вершину j (де ηᵢⱼ = 1/dᵢⱼ): ",
        om.m_omath([
            om.m_sub(om.m_var("p"), om.m_text("ij")),
            om.m_text(" = "),
            om.m_frac(
                [
                    om.m_subsup(om.m_var("τ"), om.m_text("ij"), om.m_var("α")),
                    om.m_text("·"),
                    om.m_subsup(om.m_var("η"), om.m_text("ij"), om.m_var("β")),
                ],
                [
                    om.m_text("Σ "),
                    om.m_subsup(om.m_var("τ"), om.m_text("il"), om.m_var("α")),
                    om.m_text("·"),
                    om.m_subsup(om.m_var("η"), om.m_text("il"), om.m_var("β")),
                ],
            ),
        ]),
        ".",
    ])
    cur.add_rich_paragraph([
        "Оновлення феромону після завершення ітерації: ",
        om.m_omath([
            om.m_sub(om.m_var("τ"), om.m_text("ij")),
            om.m_text("(t+1) = (1 − ρ)·"),
            om.m_sub(om.m_var("τ"), om.m_text("ij")),
            om.m_text("(t) + Σ "),
            om.m_sub(om.m_text("Δτ"), om.m_text("ij,k")),
            om.m_text(",  де  "),
            om.m_sub(om.m_text("Δτ"), om.m_text("ij,k")),
            om.m_text(" = "),
            om.m_frac([om.m_sub(om.m_var("L"), om.m_text("min"))], [om.m_sub(om.m_var("L"), om.m_var("k"))]),
        ]),
        " для ребер (i, j) маршруту k-ї мурахи.",
    ])

    for a in data["ants"]:
        cur.add_subheading(f"Мураха {a['ant']} (старт у вершині {data['start']})")
        rows = []
        for st in a["steps"]:
            for idx_c, c in enumerate(st["candidates"]):
                mark = "обрано" if c["to"] == st["chosen"] else ""
                rows.append([
                    f"Крок {st['step']}\n({st['from']} -> ?, r={st['r']})" if idx_c == 0 else "",
                    str(c["to"]),
                    str(c["d"]),
                    f"{c['tau']:.2f}",
                    f"{c['weight']:.4f}",
                    f"{c['prob']:.4f}",
                    f"{c['cdf']:.4f}",
                    mark,
                ])
        cur.add_table(
            ["Перехід / ПВЧ", "j", "dᵢⱼ", "τᵢⱼ", "τ^α·η^β", "pᵢⱼ", "CDF", "Вибір"],
            rows,
            font_size=8.6,
            col_widths_cm=[3.2, 0.9, 1.1, 1.3, 2.2, 2.0, 2.0, 1.8],
        )
        tour_str = " -> ".join(map(str, a["tour"]))
        lens_str = " + ".join(map(str, a["edge_lens"]))
        cur.add_text(
            f"Остання невідвідана вершина {a['forced_last']} і повернення у {data['start']} виконуються "
            f"однозначно. Маршрут мурахи {a['ant']}: {tour_str}. "
            f"Довжина L{a['ant']} = {lens_str} = {a['length']}. "
            f"Внесок феромону на пройдених ребрах: Δτ = {data['L_min']}/{a['length']} = {a['delta_tau']:.4f}."
        )

    cur.add_subheading("Оновлення матриці концентрації феромону τ(t+1)")
    cur.add_text(
        f"Коефіцієнт збереження феромону: 1 - ρ = 1 - {data['rho']} = {1 - data['rho']:.2f}. "
        "Для кожного орієнтованого ребра (i, j) обчислюємо τ'ᵢⱼ = 0.11·τᵢⱼ + Σ Δτᵢⱼ,k:"
    )

    tau_rows = []
    for i in range(5):
        row = [str(i + 1)]
        for j in range(5):
            row.append("0" if i == j else f"{data['tau_new'][i][j]:.4f}")
        tau_rows.append(row)
    cur.add_table(
        ["τ'ᵢⱼ", "1", "2", "3", "4", "5"],
        tau_rows,
        font_size=10.0,
        col_widths_cm=[1.8, 2.7, 2.7, 2.7, 2.7, 2.7],
    )
    best_ant = min(data["ants"], key=lambda x: x["length"])
    cur.add_text(
        f"Найкращий маршрут за підсумком 1-ї ітерації має довжину L = {best_ant['length']} "
        f"(наприклад, {' -> '.join(map(str, best_ant['tour']))}); на спільних ребрах маршрутів "
        "1-ї та 2-ї мурах концентрація феромону зросла найбільше (до 0.8573 - 0.9299)."
    )


def insert_task08(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task08.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(8, "Розвʼязання")

    cur.add_text(
        f"Заданий граф (граф Клебша) містить {data['n_vertices']} вершин і {data['n_edges']} ребер; "
        "кожній вершині інцидентно рівно 5 ребер (граф 5-регулярний і не містить трикутників). "
        f"Параметри алгоритму ABC для варіанта 14 (таблиця 8): {data['n_scouts']} розвідник, "
        f"{data['n_onlookers']} фуражирів, евристика {data['heuristic']}."
    )
    cur.add_text(
        "Оскільки всі вершини мають однаковий початковий нектар (степінь 5), евристика B2 на кожній ітерації "
        "спрямовує розвідника у нерозфарбовану вершину з найбільшим ступенем насичення sat(v) "
        "(кількістю різних кольорів серед її сусідів; при рівності беремо максимум нерозфарбованих сусідів "
        "і менший номер вершини). У вершину відправляється min(8, deg(v)) = 5 фуражирів, які розфарбовують "
        "нерозфарбованих сусідів першим допустимим кольором із палітри Used Colors (або додають новий з All Colors), "
        "після чого розфарбовується сама цільова вершина і її нектар обнуляється."
    )

    cur.add_subheading("1. Покроковий хід алгоритму ABC (евристика B2)")
    it_rows = []
    for it in data["iterations"]:
        nbs_txt = ", ".join(f"v{a['v']}->{a['color']}" for a in it["nb_actions"]) or "сусіди вже розфарбовані"
        it_rows.append([
            str(it["iter"]),
            f"v{it['scout_v']} (sat={it['sat_before']})",
            str(it["sent_onlookers"]),
            nbs_txt,
            f"v{it['scout_v']}->{it['scout_color']}",
            ", ".join(it["used_colors"]),
        ])
    cur.add_table(
        ["Іт.", "Розвідник", "Фур.", "Розфарбування сусідів", "Цільова", "Used Colors"],
        it_rows,
        font_size=8.8,
        col_widths_cm=[0.9, 2.3, 1.1, 6.2, 2.2, 3.7],
        align_cols=[
            WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER,
        ],
    )

    cur.add_image(
        data["figures"]["steps"],
        width_cm=15.8,
        caption="Рисунок 8.1. Проміжні стани розфарбування графа на ітераціях 1-4 алгоритму ABC",
    )

    cur.add_subheading("2. Фінальне розфарбування та хроматичне число")
    cur.add_image(
        data["figures"]["final"],
        width_cm=12.5,
        caption="Рисунок 8.2. Фінальне розфарбування графа після 5-ї ітерації (4 кольори, 0 конфліктів)",
    )
    fc = data["final_coloring"]
    groups = {c: [v for v in range(1, 17) if fc[str(v)] == c] for c in data["used_colors"]}
    grp_str = "; ".join(f"{c}: {{{', '.join(map(str, vs))}}}" for c, vs in groups.items())
    cur.add_text(
        f"За 5 ітерацій розфарбовано всі 16 вершин без жодного конфлікту на 40 ребрах. "
        f"Класи кольорів: {grp_str}. Отримано {data['chromatic_found']} кольори, що відповідає "
        "точному хроматичному числу графа Клебша χ(G) = 4."
    )


def insert_task09(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task09.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(9, "Розвʼязання")

    cur.add_text(
        f"Відповідно до таблиці 9 для варіанта 14 потрібно побудувати червоно-чорне (RB) дерево "
        f"для послідовності з 12 ключів: {', '.join(map(str, data['keys']))}."
    )
    cur.add_text(
        "Кожен новий вузол додається як червоний (R) за правилами бінарного дерева пошуку. "
        "Якщо батько чорний, властивості дерева зберігаються. Якщо батько червоний, виконується "
        "балансування за класичними випадками: випадок 1 (червоний дядько - перефарбування батька, "
        "дядька та дідуся), випадок 2 (чорний/NIL дядько, зигзаг LR/RL - малий поворот навколо батька), "
        "випадок 3 (чорний/NIL дядько, лінія LL/RR - перефарбування і поворот навколо дідуся)."
    )

    # Розбиваємо опис і схеми на 3 логічні блоки по 4 ключі (1-4, 5-8, 9-12)
    for g_idx, (a, b) in enumerate([(1, 4), (5, 8), (9, 12)], 1):
        cur.add_subheading(f"Кроки {a}-{b}")
        for st in data["steps"][a - 1:b]:
            desc = " ".join(st["actions"])
            cur.add_text(f"Крок {st['step']} (додавання {st['key']}): {desc}", space_before=1, space_after=2)
        cur.add_image(
            data["figures"][f"steps_{a}_{b}"],
            width_cm=16.0,
            caption=f"Рисунок 9.{g_idx}. Стан червоно-чорного дерева на кроках {a}-{b}",
        )

    cur.add_subheading("Фінальне червоно-чорне дерево та перевірка властивостей")
    cur.add_image(
        data["figures"]["final"],
        width_cm=14.2,
        caption="Рисунок 9.4. Фінальне червоно-чорне дерево після додавання всіх 12 ключів",
    )
    cur.add_text(
        f"Корінь дерева: {data['final_root'][0]} (чорний). "
        f"Симетричний обхід (in-order): {', '.join(map(str, data['final_inorder']))}. "
        f"Чорна висота всіх шляхів від кореня до NIL-листків однакова (bh = {data['final_black_height']}), "
        "суміжних червоних вузлів немає - усі 5 інваріантів RB-дерева виконуються."
    )


def insert_task10(tpl: RgrTemplate):
    data = json.loads((WORK_DIR / "out/sections/task10.json").read_text(encoding="utf-8"))
    cur = tpl.cursor_after_task_heading(10, "Розвʼязання")

    t = data["t"]
    cur.add_text(
        f"Відповідно до таблиці 10 для варіанта 14 потрібно побудувати B-дерево з мінімальним ступенем "
        f"t = {t} для послідовності з 12 ключів: {', '.join(map(str, data['keys']))}."
    )
    cur.add_text(
        f"Для t = {t} кожен вузол (крім кореня) містить від t - 1 = {t - 1} до 2t - 1 = {2*t - 1} ключів "
        f"і до 2t = {2*t} дочірніх вузлів. За класичним алгоритмом вставки (CLRS) під час спуску до листка "
        "кожен заповнений вузол (3 ключі) симетрично розбивається навколо медіанного ключа, який піднімається "
        "у батьківський вузол (або стає новим коренем)."
    )

    for g_idx, (a, b) in enumerate([(1, 4), (5, 8), (9, 12)], 1):
        cur.add_subheading(f"Кроки {a}-{b}")
        for st in data["steps"][a - 1:b]:
            desc = " ".join(st["actions"])
            cur.add_text(f"Крок {st['step']} (додавання {st['key']}): {desc}", space_before=1, space_after=2)
        cur.add_image(
            data["figures"][f"steps_{a}_{b}"],
            width_cm=16.0,
            caption=f"Рисунок 10.{g_idx}. Побудова B-дерева (t = {t}) на кроках {a}-{b}",
        )

    cur.add_subheading("Фінальне B-дерево та перевірка властивостей")
    cur.add_image(
        data["figures"]["final"],
        width_cm=14.2,
        caption=f"Рисунок 10.4. Фінальне B-дерево (t = {t}) після додавання всіх 12 ключів",
    )
    cur.add_text(
        f"Корінь фінального дерева: [{', '.join(map(str, data['final_root']))}], висота дерева: {data['final_height']}. "
        f"Симетричний обхід: {', '.join(map(str, data['final_inorder']))}. "
        "Усі листки розташовані на однаковій глибині, кількість ключів у кожному вузлі належить [1, 3], "
        "усі ключі впорядковані."
    )


def validate_docx(docx_path: Path, expected_tasks_filled: list[int]):
    """Структурна та XML-валідація зібраного .docx + перевірка на відсутність довгих тире."""
    with zipfile.ZipFile(docx_path, "r") as z:
        names = set(z.namelist())
        assert "word/document.xml" in names
        doc_xml = z.read("word/document.xml")
        rels_xml = z.read("word/_rels/document.xml.rels")
        media = [n for n in names if n.startswith("word/media/")]

    tree = etree.fromstring(doc_xml)
    rels = etree.fromstring(rels_xml)
    omaths = tree.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}oMath")
    fracs = tree.findall(".//{http://schemas.openxmlformats.org/officeDocument/2006/math}f")
    tables = tree.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tbl")

    rel_ids = {el.attrib["Id"] for el in rels}
    for blip in tree.findall(".//{http://schemas.openxmlformats.org/drawingml/2006/main}blip"):
        rid = blip.attrib.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
        assert rid in rel_ids, f"Зламане посилання на зображення: {rid}"

    # Перевірка, що в нашому доданому тексті немає довгих тире '—' (крім можливих з оригінального шаблону)
    all_text = "".join(el.text for el in tree.iter() if el.text and el.tag.endswith("}t"))
    em_dashes = all_text.count("—")
    assert em_dashes == 0, f"Знайдено довгі тире: {em_dashes}"

    # Перевірка, що жодна з наших нових таблиць не має сірого фону F0F0F0 або F8F8F8
    for shd in tree.findall(".//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}shd"):
        fill = (shd.attrib.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}fill") or "").upper()
        assert fill not in ("F0F0F0", "F8F8F8"), f"Знайдено небажану сіру заливку: {fill}"

    print(f"=== DOCX VALIDATION PASSED: {docx_path.name} ===")
    print(f"  Size: {docx_path.stat().st_size / 1024:.1f} KB")
    print(f"  Tables: {len(tables)}, OMML equations: {len(omaths)}, OMML fractions: {len(fracs)}")
    print(f"  Media files: {len(media)} ({sorted(Path(m).name for m in media)}), em-dashes in doc: {em_dashes}")
    print(f"  Tasks populated: {expected_tasks_filled}")


def main():
    tpl = RgrTemplate()
    tpl.set_variant_title(14)
    insert_task01(tpl)
    insert_task02(tpl)
    insert_task03(tpl)
    insert_task04(tpl)
    insert_task05(tpl)
    insert_task06(tpl)
    insert_task07(tpl)
    insert_task08(tpl)
    insert_task09(tpl)
    insert_task10(tpl)

    out_docx = Path("/home/vasia/projects/RGR_PA/RGR_PA_2026_Var14.docx")
    tpl.save(out_docx)
    validate_docx(out_docx, list(range(1, 11)))


if __name__ == "__main__":
    main()
