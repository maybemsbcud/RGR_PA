"""Конструктор нативних Word OMML-формул (<m:oMath> / <m:oMathPara>)."""
from fractions import Fraction
from lxml import etree

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = f"{{{M_NS}}}"
W = f"{{{W_NS}}}"


def _el(tag: str, *children):
    node = etree.Element(tag)
    for ch in children:
        if ch is not None:
            node.append(ch)
    return node


def m_run(text: str, italic: bool = True, size_half_pt: int = 26):
    """Один математичний run (<m:r>) зі шрифтом Cambria Math."""
    r = _el(f"{M}r")
    if not italic:
        rpr_m = _el(f"{M}rPr")
        sty = _el(f"{M}sty")
        sty.set(f"{M}val", "p")  # plain (upright)
        rpr_m.append(sty)
        r.append(rpr_m)
    rpr_w = _el(f"{W}rPr")
    rfonts = _el(f"{W}rFonts")
    rfonts.set(f"{W}ascii", "Cambria Math")
    rfonts.set(f"{W}hAnsi", "Cambria Math")
    rpr_w.append(rfonts)
    sz = _el(f"{W}sz")
    sz.set(f"{W}val", str(size_half_pt))
    rpr_w.append(sz)
    r.append(rpr_w)
    t = _el(f"{M}t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


def m_text(text: str, size_half_pt: int = 26):
    """Прямий (некурсивний) текст/число/оператор у формулі."""
    return m_run(text, italic=False, size_half_pt=size_half_pt)


def m_var(name: str, size_half_pt: int = 26):
    """Курсивна змінна."""
    return m_run(name, italic=True, size_half_pt=size_half_pt)


def m_frac(num_elems, den_elems, frac_type: str = "bar"):
    """Звичайний «двоповерховий» дріб (<m:f>)."""
    if isinstance(num_elems, (str, int)):
        num_elems = [m_text(str(num_elems))]
    elif not isinstance(num_elems, list):
        num_elems = [num_elems]
    if isinstance(den_elems, (str, int)):
        den_elems = [m_text(str(den_elems))]
    elif not isinstance(den_elems, list):
        den_elems = [den_elems]
    fpr = _el(f"{M}fPr")
    ft = _el(f"{M}type")
    ft.set(f"{M}val", frac_type)
    fpr.append(ft)
    num = _el(f"{M}num", *num_elems)
    den = _el(f"{M}den", *den_elems)
    return _el(f"{M}f", fpr, num, den)


def m_fraction_val(val: Fraction, signed: bool = False, show_plus: bool = False, size_half_pt: int = 26) -> list:
    """Повертає список OMML-елементів для точного дробу Fraction."""
    elems = []
    neg = val < 0
    aval = abs(val)
    if neg:
        elems.append(m_text(" − " if signed else "−", size_half_pt))
    elif show_plus:
        elems.append(m_text(" + ", size_half_pt))
    if aval.denominator == 1:
        elems.append(m_text(str(aval.numerator), size_half_pt))
    else:
        elems.append(m_frac([m_text(str(aval.numerator), size_half_pt)],
                            [m_text(str(aval.denominator), size_half_pt)]))
    return elems


def m_sub(base, sub):
    """Нижній індекс (<m:sSub>)."""
    base_list = base if isinstance(base, list) else [base]
    sub_list = sub if isinstance(sub, list) else [sub]
    return _el(f"{M}sSub", _el(f"{M}e", *base_list), _el(f"{M}sub", *sub_list))


def m_sup(base, sup):
    """Верхній індекс (<m:sSup>)."""
    base_list = base if isinstance(base, list) else [base]
    sup_list = sup if isinstance(sup, list) else [sup]
    return _el(f"{M}sSup", _el(f"{M}e", *base_list), _el(f"{M}sup", *sup_list))


def m_subsup(base, sub, sup):
    """Одночасно нижній і верхній індекси (<m:sSubSup>), напр. x_1^{(2)}."""
    base_list = base if isinstance(base, list) else [base]
    sub_list = sub if isinstance(sub, list) else [sub]
    sup_list = sup if isinstance(sup, list) else [sup]
    return _el(
        f"{M}sSubSup",
        _el(f"{M}e", *base_list),
        _el(f"{M}sub", *sub_list),
        _el(f"{M}sup", *sup_list),
    )


def m_delim(inner_elems, beg: str = "(", end: str = ")"):
    """Дужки, що масштабуються під висоту дробів (<m:d>)."""
    if not isinstance(inner_elems, list):
        inner_elems = [inner_elems]
    dpr = _el(f"{M}dPr")
    b = _el(f"{M}begChr")
    b.set(f"{M}val", beg)
    e = _el(f"{M}endChr")
    e.set(f"{M}val", end)
    dpr.append(b)
    dpr.append(e)
    return _el(f"{M}d", dpr, _el(f"{M}e", *inner_elems))


def m_omath(elements: list):
    """Обгортає елементи у <m:oMath> (для вставки в абзац)."""
    return _el(f"{M}oMath", *elements)


def m_omath_para(elements: list):
    """Обгортає елементи у <m:oMathPara> (виключна формула по центру)."""
    return _el(f"{M}oMathPara", m_omath(elements))


def x_var(idx: int, iter_k: int | str | None = None, size_half_pt: int = 26):
    """Зручний хелпер для змінної x_i або x_i^{(k)}."""
    if iter_k is None:
        return m_sub(m_var("x", size_half_pt), m_text(str(idx), size_half_pt))
    return m_subsup(
        m_var("x", size_half_pt),
        m_text(str(idx), size_half_pt),
        m_text(f"({iter_k})", size_half_pt),
    )
