"""Implementation planner — ordered build steps for Ralph5Ultra.

Produces a deterministic sequence of implementation steps from the
module plan's topological order, with acceptance tests attached to
each step. The plan is a proposal: Ralph5Ultra builds only after
recorded human approval and a SAIL lease (INTEGRATION_CONTRACT.md
section 5). Dreamweaver cannot authorize or deploy it.
"""

from ..intelligence.dependency_analyzer import topological_order


def plan_implementation(modules: list[dict], dependencies: dict) -> dict:
    order, cycle = topological_order(modules)
    if cycle:
        raise ValueError(f"cannot plan implementation: dependency cycle {cycle}")
    steps = []
    for i, name in enumerate(order, start=1):
        module = next(m for m in modules if m["name"] == name)
        steps.append({
            "step": i,
            "module": name,
            "action": f"Implement module '{name}' ({module['source']}).",
            "depends_on": module["depends_on"],
            "acceptance_tests": module.get("tests_required", []),
            "authorization_required": name in ("governance", "ledger"),
        })
    steps.append({
        "step": len(steps) + 1,
        "module": None,
        "action": "Run full test suite; verify all tests pass before handoff.",
        "depends_on": order,
        "acceptance_tests": ["full test suite green"],
        "authorization_required": False,
    })
    return {
        "steps": steps,
        "build_order": order,
        "handoff_note": "Proposal only. Build requires SAIL authorization and "
                        "recorded human approval; this planner grants neither.",
    }
