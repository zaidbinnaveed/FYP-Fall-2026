"""Vercel entry point for the Aster-only public API."""

from pathlib import Path

from fastapi import Depends

from app.assistant_public import create_app
from app.core.config import Settings
from app.routers.assistant import enforce_rate_limit, post_message

root = Path(__file__).resolve().parents[1]
app = create_app(Settings(app_profile="demo", assistant_docs_root=str(root)))
for path in ("/api/aster", "/api/aster.py"):
    app.add_api_route(
        path,
        post_message,
        methods=["POST"],
        dependencies=[Depends(enforce_rate_limit)],
    )
