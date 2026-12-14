# Перевірка допустимості кольору для вершини v
def is_valid_color(graph, assignment, v, color):
    for nb in graph[v]:
        if assignment.get(nb) == color:
            return False
    return True


# Обчислення доступних кольорів (домену) для нерозфарбованої вершини v
def get_available_colors(graph, assignment, v, colors):
    used = {assignment[nb] for nb in graph[v] if nb in assignment}
    return [c for c in colors if c not in used]


# Backtracking без евристики (фіксований порядок вершин)
def solve_backtracking_plain(graph, colors, order=None):
    vertices = list(order) if order is not None else sorted(graph.keys())
    assignment = {}
    stats = {"nodes": 0, "backtracks": 0, "checks": 0}
    trace = []

    def backtrack(idx):
        if idx == len(vertices):
            return True
        v = vertices[idx]
        for c in colors:
            stats["checks"] += 1
            if is_valid_color(graph, assignment, v, c):
                assignment[v] = c
                stats["nodes"] += 1
                trace.append(("assign", v, c, None))
                if backtrack(idx + 1):
                    return True
                # Відкат: скасовуємо присвоєння
                del assignment[v]
                stats["backtracks"] += 1
                trace.append(("backtrack", v, c, None))
        return False

    solved = backtrack(0)
    return (dict(assignment) if solved else None), stats, trace


# Backtracking з евристикою MRV (мінімальна кількість залишкових значень)
def solve_backtracking_mrv(graph, colors):
    vertices = sorted(graph.keys())
    assignment = {}
    stats = {"nodes": 0, "backtracks": 0, "checks": 0}
    trace = []

    def select_mrv_vertex():
        unassigned = [v for v in vertices if v not in assignment]
        best_v = None
        best_dom = None
        for v in unassigned:
            dom = get_available_colors(graph, assignment, v, colors)
            stats["checks"] += len(graph[v])
            if best_dom is None or len(dom) < len(best_dom):
                best_v = v
                best_dom = dom
                if len(best_dom) == 0:
                    break  # Раннє виявлення тупику
        return best_v, best_dom

    def backtrack():
        if len(assignment) == len(vertices):
            return True
        v, domain = select_mrv_vertex()
        if not domain:
            stats["backtracks"] += 1
            trace.append(("dead_end", v, None, []))
            return False
        for c in domain:
            assignment[v] = c
            stats["nodes"] += 1
            trace.append(("assign", v, c, list(domain)))
            if backtrack():
                return True
            del assignment[v]
            stats["backtracks"] += 1
            trace.append(("backtrack", v, c, list(domain)))
        return False

    solved = backtrack()
    return (dict(assignment) if solved else None), stats, trace
