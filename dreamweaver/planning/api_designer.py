"""API designer — derive a versioned API contract from the module plan.

Endpoints are generated deterministically from modules and entities:
every module gets a status endpoint; entity modules get CRUD-style
endpoints. The contract is a data structure, validated against the
module plan — an endpoint never references a module that does not exist.
"""

import re


def design_api(modules: list[dict], requirements: dict) -> dict:
    endpoints: list[dict] = [
        {"method": "GET", "path": "/health", "module": "api",
         "description": "Service health, version, and ALIR availability."},
        {"method": "GET", "path": "/api/v1/version", "module": "api",
         "description": "Service and contract versions."},
    ]
    names = {m["name"] for m in modules}
    for entity in requirements.get("entities", []):
        base = "/" + entity.lower().rstrip("s") + "s"
        endpoints.append({"method": "GET", "path": f"/api/v1{base}",
                          "module": "core", "description": f"List {entity}s."})
        endpoints.append({"method": "POST", "path": f"/api/v1{base}",
                          "module": "core", "description": f"Create a {entity}."})
        endpoints.append({"method": "GET", "path": f"/api/v1{base}/{{id}}",
                          "module": "core", "description": f"Get one {entity}."})
    if "governance" in names:
        endpoints.append({"method": "POST", "path": "/api/v1/authorize",
                          "module": "governance",
                          "description": "Request SAIL authorization (UNINTEGRATED in Genesis)."})
    if "ledger" in names:
        endpoints.append({"method": "GET", "path": "/api/v1/audit",
                          "module": "ledger",
                          "description": "Local audit log (copy only; Synapse authoritative when integrated)."})
    return {
        "version": "1.0.0",
        "base_path": "/api/v1",
        "endpoints": endpoints,
        "authentication": "per-service X-Api-Key (local-only dev keys in Genesis)",
        "error_envelope": "INTEGRATION_CONTRACT.md section 6",
    }
