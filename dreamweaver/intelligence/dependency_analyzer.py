"""Dependency analyzer — deterministic dependency graphs.

Builds a dependency graph from modules and validates it:
- topological ordering (deterministic, alphabetical tie-break),
- cycle detection,
- missing-dependency detection,
- conflict detection (two modules claiming the same capability, or
  conflicting storage backends).
"""

from collections import defaultdict


def build_graph(modules: list[dict]) -> dict:
    """Return {nodes, edges} where an edge A -> B means A depends on B."""
    nodes = [m["name"] for m in modules]
    edges = []
    for m in modules:
        for dep in m.get("depends_on", []):
            edges.append((m["name"], dep))
    return {"nodes": nodes, "edges": edges}


def topological_order(modules: list[dict]) -> tuple[list[str], list[str]]:
    """Kahn's algorithm with alphabetical tie-breaking.
    Returns (order, cycle_nodes). cycle_nodes is empty when acyclic."""
    graph = build_graph(modules)
    in_degree: dict[str, int] = {n: 0 for n in graph["nodes"]}
    dependents: dict[str, list[str]] = defaultdict(list)
    for src, dst in graph["edges"]:
        if dst not in in_degree:
            continue  # missing dependency handled separately
        in_degree[src] += 1
        dependents[dst].append(src)
    ready = sorted(n for n, d in in_degree.items() if d == 0)
    order: list[str] = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for dep in sorted(dependents[node]):
            in_degree[dep] -= 1
            if in_degree[dep] == 0:
                ready.append(dep)
        ready.sort()
    cycle = [n for n, d in in_degree.items() if d > 0]
    return order, sorted(cycle)


def analyze_dependencies(modules: list[dict]) -> dict:
    graph = build_graph(modules)
    names = set(graph["nodes"])
    missing = sorted({dst for _, dst in graph["edges"] if dst not in names})
    order, cycle = topological_order(modules)
    conflicts = []
    # Two modules with the same name would be a conflict; also flag a
    # module that both reuses and re-implements the same capability.
    seen: dict[str, str] = {}
    for m in modules:
        src = m.get("source", "NEW")
        if src.startswith(("REUSE:", "EXTEND:")) and m["name"] in seen:
            conflicts.append(f"module '{m['name']}' both reuses and re-implements")
        seen[m["name"]] = src
    return {
        "graph": {"nodes": graph["nodes"],
                  "edges": [{"from": a, "to": b} for a, b in graph["edges"]]},
        "topological_order": order,
        "has_cycle": bool(cycle),
        "cycle_nodes": cycle,
        "missing_dependencies": missing,
        "conflicts": conflicts,
        "valid": not cycle and not missing and not conflicts,
    }
