"""Component detector — identify components inside a local codebase.

Deterministic static analysis: scans Python files for top-level
class/function definitions and FastAPI route decorators, without
importing or executing anything. Output is a component inventory with
provenance DETERMINISTIC.
"""

import ast
import os

MAX_FILES = 200


def detect_components(path: str) -> dict:
    if not os.path.isdir(path):
        return {"path": path, "exists": False, "components": []}
    components: list[dict] = []
    scanned = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in
                   {".venv", "__pycache__", ".git", ".pytest_cache", "data"}]
        for name in sorted(files):
            if not name.endswith(".py") or scanned >= MAX_FILES:
                continue
            full = os.path.join(root, name)
            scanned += 1
            try:
                with open(full, encoding="utf-8") as fh:
                    tree = ast.parse(fh.read())
            except (SyntaxError, UnicodeDecodeError, OSError):
                continue
            rel = os.path.relpath(full, path)
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    components.append({
                        "kind": "class", "name": node.name, "file": rel,
                        "provenance": "DETERMINISTIC",
                    })
                elif isinstance(node, ast.FunctionDef):
                    is_route = any(
                        isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                        and d.func.attr in ("get", "post", "put", "delete", "patch")
                        for d in node.decorator_list)
                    components.append({
                        "kind": "route" if is_route else "function",
                        "name": node.name, "file": rel,
                        "provenance": "DETERMINISTIC",
                    })
    return {"path": path, "exists": True, "scanned_files": scanned,
            "components": components, "component_count": len(components)}
