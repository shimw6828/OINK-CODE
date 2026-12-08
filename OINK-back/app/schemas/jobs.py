from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.sequences import ExampleTracksResponse


class JobSubmission(BaseModel):
    fasta: str = Field(min_length=1, max_length=220_000)


class JobStatus(BaseModel):
    job_id: str
    status: Literal["running", "completed", "failed"]
    elapsed_seconds: float
    result_url: str | None = None


class HiCHeatmap(BaseModel):
    tissue: str
    size: int
    data_url: str


class JobResult(BaseModel):
    job_id: str
    result_kind: Literal["all_tracks", "selected_tracks", "selected_hic"] = "all_tracks"
    matches_submitted_sequence: bool = False
    prediction: ExampleTracksResponse | None = None
    heatmaps: list[HiCHeatmap] | None = None
