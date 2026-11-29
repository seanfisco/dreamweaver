"""Canonical JSON + SHA-256 hashing, per CONTRACTS.md section 2.

Canonical serialization: JSON, sort_keys=True, separators=(",", ":"),
ensure_ascii=False, allow_nan=False, UTF-8. The hash field itself is
excluded from its own hash input. No LLM determines integrity.
"""

import hashlib
import json


def canonical_bytes(obj) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_hex(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()
