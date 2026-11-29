"""Repository analyzer — inspect a local project directory.

Deterministic, read-only, offline. Walks a directory (bounded depth,
bounded file count), counts Python modules, and extracts declared
dependencies from requirements.txt / pyproject.toml when present.
Never executes code, never touches the network, never writes.
"""

import os

MAX_FILES = 500
MAX_DEPTH = 6
IGNORED = {".venv", "__pycache__", ".git", ".pytest_cache", "node_modules", "data"}


def analyze_repository(path: str) -> dict:
    if not os.path.isdir(path):
        return {"path": path, "exists": False, "error": "directory not found"}
    py_files: list[str] = []
    total_files = 0
    truncated = False
    for root, dirs, files in os.walk(path):
        depth = root[len(path):].count(os.sep)
        if depth > MAX_DEPTH:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in IGNORED]
        for name in files:
            total_files += 1
            if len(py_files) >= MAX_FILES:
                truncated = True
                continue
            if name.endswith(".py"):
                py_files.append(os.path.relpath(os.path.join(root, name), path))
    dependencies = _read_dependencies(path)
    return {
        "path": path,
        "exists": True,
        "python_files": len(py_files),
        "total_files": total_files,
        "truncated": truncated,
        "sample_files": sorted(py_files)[:20],
        "declared_dependencies": dependencies,
        "analysis_method": "deterministic-read-only",
    }


def _read_dependencies(path: str) -> list[str]:
    req = os.path.join(path, "requirements.txt")
    if os.path.isfile(req):
        deps = []
        with open(req, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line and not line.startswith("#"):
                    deps.append(line)
        return deps
    return []
