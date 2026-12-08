from pydantic import BaseModel, Field


class SequenceInspectRequest(BaseModel):
    fasta: str = Field(
        min_length=1,
        max_length=100_000,
        description="One DNA sequence, optionally preceded by a FASTA header.",
        examples=[">example\nACGTNACGT"],
    )


class SequenceInspection(BaseModel):
    length_bp: int = Field(ge=1)
    base_counts: dict[str, int]
    gc_percent: float = Field(ge=0, le=100)
    matches_model_window: bool


class TrackValues(BaseModel):
    index: int
    name: str | None = None
    values: list[float]


class ExampleTracksResponse(BaseModel):
    sequence_id: str
    num_tracks: int
    num_bins: int
    bin_size_bp: int | None = None
    tracks: list[TrackValues]
