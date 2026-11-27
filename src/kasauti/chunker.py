import ast


def find_units(source):
    """Find top-level functions and classes in the source code.

    Returns a list. Each item has a name, a start line and an end line.
    Returns None if the code cannot be parsed.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None

    units = []
    for node in tree.body:
        is_function = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        is_class = isinstance(node, ast.ClassDef)
        if not (is_function or is_class):
            continue

        start = node.lineno
        if node.decorator_list:
            start = node.decorator_list[0].lineno

        unit = {"name": node.name, "start": start, "end": node.end_lineno}
        units.append(unit)
    return units


def units_touched(units, changed_lines):
    """Return the units that contain at least one changed line."""
    touched = []
    for unit in units:
        for line in changed_lines:
            if unit["start"] <= line <= unit["end"]:
                touched.append(unit)
                break
    return touched