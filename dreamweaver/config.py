"""Configuration. Local-only, offline-first.

No external API keys, no remote endpoints, no telemetry. The only
"endpoints" are the local UNINTEGRATED adapter placeholders, which are
never called. Everything runs against a local SQLite store.
"""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DREAMWEAVER_DATA_DIR", os.path.join(BASE_DIR, "data"))
DATABASE_URL = os.environ.get(
    "DREAMWEAVER_DATABASE_URL",
    f"sqlite:///{os.path.join(DATA_DIR, 'dreamweaver.db')}",
)

# Integration adapters: UNINTEGRATED in Genesis 1.0.0. These values are
# recorded for documentation only; no HTTP client is ever created
# against them and no request is ever sent.
SAIL_BASE_URL = os.environ.get("SAIL_BASE_URL", "http://127.0.0.1:8001")
SYNAPSE_BASE_URL = os.environ.get("SYNAPSE_BASE_URL", "http://127.0.0.1:8000")
RALPH_BASE_URL = os.environ.get("RALPH_BASE_URL", "http://127.0.0.1:8004")

# ALIR: DeterministicProvider is the only live provider on this Linux VM.
# Apple providers are stubs (available() == False). No PCC, no remote model.
ALIR_SPEC_VERSION = "1.0"
