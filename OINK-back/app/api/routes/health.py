from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    """Check that the API process is responding (not GPU/model readiness)."""
    return {"status": "ok", "service": "oink-api"}
