"""
app/api/__init__.py
────────────────────
Re-exports the combined APIRouter so main.py can import it with:

    from app.api.endpoints import router as api_router
"""
from app.api.endpoints import router

__all__ = ["router"]
