"""Dreamweaver entry point. Local-only server (127.0.0.1)."""

import uvicorn

from dreamweaver.api import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8006)
