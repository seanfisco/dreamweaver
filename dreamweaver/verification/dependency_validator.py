"""Dependency validator — validate a dependency graph.

Checks for cycles, missing dependencies, and conflicts, and verifies
that every adapter module references a project that is actually
registered in the local registry. An adapter to an unregistered
project is an error: Dreamweaver never invents integrations.
"""

from ..intelligence.dependency_analyzer import analyze_dependencies


def validate_dependencies(arch: dict, registered_project_ids: set[str]) -> dict:
    analysis = analyze_dependencies(arch["modules"])
    errors: list[str] = []
    if analysis["has_cycle"]:
        errors.append(f"dependency cycle: {analysis['cycle_nodes']}")
    if analysis["missing_dependencies"]:
        errors.append(f"missing dependencies: {analysis['missing_dependencies']}")
    if analysis["conflicts"]:
        errors.extend(analysis["conflicts"])
    # Adapter modules must reference registered projects.
    for module in arch["modules"]:
        source = module.get("source", "")
        if source.startswith(("REUSE:", "EXTEND:")):
            target = source.split(":", 1)[1]
            if target not in registered_project_ids:
                errors.append(
                    f"adapter '{module['name']}' references unregistered project '{target}'")
    return {
        "valid": analysis["valid"] and not errors,
        "errors": errors,
        "topological_order": analysis["topological_order"],
        "missing_dependencies": analysis["missing_dependencies"],
        "cycle_nodes": analysis["cycle_nodes"],
        "conflicts": analysis["conflicts"],
    }
