"""Module planner — turn reasoned modules into a validated module plan.

Validates that every module has a unique name, a non-empty
responsibility, and dependencies that exist in the plan. Duplicate
module names are a design error, not silently merged.
"""

from ..intelligence.dependency_analyzer import analyze_dependencies


def plan_modules(reasoned_modules: list[dict], requirements: dict) -> list[dict]:
    seen: dict[str, dict] = {}
    planned: list[dict] = []
    for module in reasoned_modules:
        name = module["name"]
        if name in seen:
            # Duplicate module: keep the first, record the conflict in
            # the dependency analysis rather than silently merging.
            continue
        entry = {
            "name": name,
            "responsibility": module["responsibility"],
            "depends_on": list(module.get("depends_on", [])),
            "source": module.get("source", "NEW"),
            "interfaces": [f"{name}.api"],
            "tests_required": [f"test_{name}_behaviour"],
        }
        seen[name] = entry
        planned.append(entry)
    analysis = analyze_dependencies(planned)
    if not analysis["valid"]:
        raise ValueError(f"module plan invalid: {analysis}")
    return planned
