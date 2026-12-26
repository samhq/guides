"""A small, readable SQL-on-FHIR view runner, for learning.

It applies a ViewDefinition to FHIR resources and returns rows. FHIRPath expressions
are evaluated by fhirpathpy. It supports everything in SQL on FHIR 2.0.0 (column,
select, forEach, forEachOrNull, unionAll, where, constants, collection columns,
getResourceKey() and getReferenceKey()), plus repeat and %rowIndex from later drafts.

    import viewrun
    rows = viewrun.run(view, resources)
"""
import json
import re
from decimal import Decimal
from functools import lru_cache

from fhirpathpy import compile as fp_compile
from fhirpathpy.models import models

R4 = models["r4"]


def _resource_key(nodes):
    return [n["id"] for n in nodes if isinstance(n, dict) and "id" in n]


def _reference_key(nodes, type_name=None):
    keys = []
    for n in nodes:
        ref = n.get("reference", "") if isinstance(n, dict) else ""
        parts = ref.split("/_history")[0].split("/")
        if len(parts) < 2:
            continue
        ref_type, key = parts[-2], parts[-1]
        # FHIRPath passes a type specifier; its name is what we compare with.
        wanted = getattr(type_name, "name", None) if type_name is not None else None
        if wanted is None or wanted == ref_type:
            keys.append(key)
    return keys


FUNCTIONS = {
    "identity": {"fn": lambda nodes: nodes, "arity": {0: []}},
    "getResourceKey": {"fn": _resource_key, "arity": {0: []}},
    "getReferenceKey": {"fn": _reference_key, "arity": {0: [], 1: ["TypeSpecifier"]}},
}


@lru_cache(maxsize=None)
def _compiled(path):
    # fhirpathpy does not define $this outside a function argument; a column of
    # primitives (such as each name.given) needs it, so we rewrite it.
    if path.startswith("$this"):
        path = "identity()" + path[len("$this"):]
    # Inside a forEach, nodes are plain JSON and fhirpathpy no longer knows their FHIR
    # type, so value.ofType(Quantity) cannot find valueQuantity. Name the field directly,
    # as the reference implementation does.
    path = re.sub(r"\.ofType\((\w+)\)", lambda m: m.group(1)[0].upper() + m.group(1)[1:], path)
    return fp_compile(path, R4, {"userInvocationTable": FUNCTIONS})


def _plain(v):
    """FHIRPath numbers come back as Decimal. Whole numbers written without a decimal point become
    int; every other number stays a Decimal, exactly as written (1.10 stays 1.10), never a float."""
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() and "." not in str(v) else v
    if isinstance(v, list):
        return [_plain(x) for x in v]
    return v


def _constants(view):
    out = {}
    for c in view.get("constant", []):
        value = next(v for k, v in c.items() if k.startswith("value"))
        out[c["name"]] = value
    return out


def _eval(node, path, env):
    return _compiled(path)(node, env)


def _product(parts):
    """Cross product of lists of partial rows: each select contributes columns to every row."""
    rows = [{}]
    for part in parts:
        rows = [{**row, **p} for row in rows for p in part]
    return rows


def _columns(sel, node, env):
    row = {}
    for col in sel["column"]:
        values = _plain(_eval(node, col["path"], env))
        if col.get("collection"):
            row[col["name"]] = values
        elif len(values) > 1:
            raise ValueError(f"column {col['name']}: path {col['path']!r} returned {len(values)} values")
        else:
            row[col["name"]] = values[0] if values else None
    return row


def _descendants(node, paths, env):
    """All nodes reached by following the repeat paths again and again (not the node itself)."""
    found = []
    for path in paths:
        for child in _eval(node, path, env):
            if isinstance(child, dict):
                found.append(child)
                found.extend(_descendants(child, paths, env))
    return found


def _select(sel, node, env):
    """Rows produced by one select element (and its nested selects) for one node."""
    for w in sel.get("where", []):
        result = _eval(node, w["path"], env)
        if result not in ([True], [False], []):
            raise ValueError(f"where path {w['path']!r} must return a boolean")
        if result != [True]:
            return []

    loop = next((k for k in ("forEach", "forEachOrNull", "repeat") if k in sel), None)
    if loop:
        if loop == "repeat":
            nodes = _descendants(node, sel["repeat"], env)
        else:
            nodes = _eval(node, sel[loop], env)
        if not nodes and loop == "forEachOrNull":
            nodes = [None]  # one row, with nulls for everything below
        inner = {k: v for k, v in sel.items() if k not in (loop, "where")}
        rows = []
        for i, n in enumerate(nodes):
            rows.extend(_select(inner, n if n is not None else {}, {**env, "rowIndex": i}))
        return rows

    parts = []
    if "column" in sel:
        parts.append([_columns(sel, node, env)])
    for child in sel.get("select", []):
        parts.append(_select(child, node, env))
    if "unionAll" in sel:
        branches = sel["unionAll"]
        names = [column_names(b) for b in branches]
        if any(n != names[0] for n in names):
            raise ValueError(f"unionAll branches must have the same columns: {names}")
        parts.append([row for b in branches for row in _select(b, node, env)])
    return _product(parts)


def column_names(sel):
    """Column names in output order, for writing tables."""
    names = [c["name"] for c in sel.get("column", [])]
    for child in sel.get("select", []):
        names += column_names(child)
    if sel.get("unionAll"):
        names += column_names(sel["unionAll"][0])
    return names


def run(view, resources):
    if view.get("status") not in (None, "draft", "active", "retired", "unknown"):
        raise ValueError("unknown status")
    env = _constants(view)
    top = {k: v for k, v in view.items() if k in ("select", "where")}
    rows = []
    for res in resources:
        if res.get("resourceType") == view["resource"]:
            rows.extend(_select(top, res, {**env, "rowIndex": 0}))
    return rows


def dumps(value):
    """JSON text for a row (or any value) from run(), writing each Decimal exactly as it is."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(k)}: {dumps(v)}" for k, v in value.items()) + "}"
    if isinstance(value, list):
        return "[" + ", ".join(dumps(v) for v in value) + "]"
    return json.dumps(value)


def run_ndjson(view, path):
    """Run a view over an NDJSON file, one resource per line, yielding rows."""
    env = _constants(view)
    top = {k: v for k, v in view.items() if k in ("select", "where")}
    with open(path) as f:
        for line in f:
            res = json.loads(line, parse_float=Decimal)  # decimals exactly as written, not floats
            if res.get("resourceType") == view["resource"]:
                yield from _select(top, res, {**env, "rowIndex": 0})
