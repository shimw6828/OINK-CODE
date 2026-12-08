from fastapi import APIRouter, HTTPException

from app.schemas.sequences import ExampleTracksResponse, SequenceInspectRequest, SequenceInspection
from app.services.sequences import inspect_fasta, load_example_tracks

router = APIRouter()


@router.post("/inspect", response_model=SequenceInspection)
async def inspect_sequence(payload: SequenceInspectRequest) -> SequenceInspection:
    """Example API: inspect one DNA/FASTA sequence without running a model."""
    try:
        return inspect_fasta(payload.fasta)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/example-tracks", response_model=ExampleTracksResponse)
async def example_tracks() -> ExampleTracksResponse:
    """Return all tracks for the fixed example sequence in one response."""
    try:
        return load_example_tracks()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="The precomputed track file is unavailable.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
