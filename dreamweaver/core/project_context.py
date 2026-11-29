"""Project context — the local context for one design session.

Assembles everything a design needs from LOCAL sources only: the
objective, the seeded registry, and the ALIR context assembler
(local registry references). No network, no external memory.
"""

from ..integrations.registry import list_projects, lookup_capabilities


class ProjectContext:
    def __init__(self, session, project_id: str, objective: str):
        self.session = session
        self.project_id = project_id
        self.objective = objective

    def registry_snapshot(self) -> dict:
        return {
            "projects": list_projects(self.session),
            "matched_capabilities": lookup_capabilities(self.session, self.objective),
        }

    def to_dict(self) -> dict:
        snapshot = self.registry_snapshot()
        return {
            "project_id": self.project_id,
            "objective": self.objective,
            "registered_projects": len(snapshot["projects"]),
            "matched_capabilities": snapshot["matched_capabilities"],
            "source": "local-registry",
        }
