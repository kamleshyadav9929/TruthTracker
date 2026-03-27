"""
app/core/database.py
─────────────────────
Async MongoDB client lifecycle management using Motor.

Usage in FastAPI routes
───────────────────────
    from app.core.database import get_db
    from motor.motor_asyncio import AsyncIOMotorDatabase

    @router.get("/example")
    async def example(db: AsyncIOMotorDatabase = Depends(get_db)):
        doc = await db["collection"].find_one({})
        return doc
"""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.core.config import get_settings

settings = get_settings()

# Module-level client — one connection pool shared across the process.
_client: AsyncIOMotorClient | None = None


async def connect_db() -> None:
    """Open the MongoDB connection pool and verify connectivity."""
    global _client
    _client = AsyncIOMotorClient(
        settings.MONGODB_URL,
        # Keep the connection pool reasonably sized for async workloads
        maxPoolSize=20,
        minPoolSize=2,
        serverSelectionTimeoutMS=5_000,
    )
    # Verify the server is reachable before accepting traffic
    await _client.admin.command("ping")
    print(f"[DB] ✅ Connected to MongoDB  →  {settings.MONGODB_URL}")


async def close_db() -> None:
    """Drain the connection pool on application shutdown."""
    global _client
    if _client is not None:
        _client.close()
        _client = None
        print("[DB] 🔌 MongoDB connection closed.")


def get_client() -> AsyncIOMotorClient:
    """Return the raw Motor client (use sparingly; prefer get_db())."""
    if _client is None:
        raise RuntimeError(
            "MongoDB client is not initialised. "
            "Ensure 'connect_db' has been awaited during application startup."
        )
    return _client


def get_db() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency that returns the active database handle.

    Inject it into route handlers with:
        db: AsyncIOMotorDatabase = Depends(get_db)
    """
    return get_client()[settings.MONGODB_DB_NAME]
