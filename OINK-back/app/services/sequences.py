"""Pure sequence operations, independent of the HTTP framework."""

import numpy as np

from app.config import MODEL_WINDOW_BP, track_file
from app.schemas.sequences import ExampleTracksResponse, SequenceInspection, TrackValues
from app.services.track_samples import load_track_names

DNA_BASES = "ACGTN"


def parse_single_fasta(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("A DNA sequence is required.")

    sequence_lines = lines[1:] if lines[0].startswith(">") else lines
    if any(line.startswith(">") for line in sequence_lines):
        raise ValueError("Only one FASTA sequence is supported per request.")

    sequence = "".join("".join(sequence_lines).split()).upper()
    if not sequence:
        raise ValueError("The FASTA record has no DNA sequence.")
    invalid = sorted(set(sequence) - set(DNA_BASES))
    if invalid:
        raise ValueError(f"Unsupported DNA character(s): {', '.join(invalid)}. Use A, C, G, T or N.")
    return sequence


def inspect_fasta(text: str) -> SequenceInspection:
    sequence = parse_single_fasta(text)
    counts = {base: sequence.count(base) for base in DNA_BASES}
    length = len(sequence)
    return SequenceInspection(
        length_bp=length,
        base_counts=counts,
        gc_percent=round(100 * (counts["G"] + counts["C"]) / length, 2),
        matches_model_window=length == MODEL_WINDOW_BP,
    )


def load_example_tracks() -> ExampleTracksResponse:
    """Read every track associated with the fixed example sequence."""
    # 部署真实模型时：增加接收“任务输出路径、所选样本”的读取函数，不再使用固定的 track_file()。
    # 校验 .npy 为 [bin, track]，用固定 metadata.json 的 track_names 对齐列；先筛选所需列再转列表。
    path = track_file()
    predictions = np.load(path, mmap_mode="r", allow_pickle=False)
    if predictions.ndim != 2 or not np.issubdtype(predictions.dtype, np.number):
        raise ValueError("The track file must contain a 2D numeric array [bins, tracks].")
    num_bins, num_tracks = predictions.shape
    if not num_bins or not num_tracks:
        raise ValueError("The track file is empty.")
    if not np.isfinite(predictions).all():
        raise ValueError("The track file contains non-finite values.")
    metadata_path = path.with_name("metadata.json")
    names = load_track_names() if metadata_path.is_file() else None
    if names is not None and len(names) != num_tracks:
        raise ValueError("metadata.json track_names count does not match the prediction array.")
    return ExampleTracksResponse(
        sequence_id="example",
        num_tracks=num_tracks,
        num_bins=num_bins,
        tracks=[
            TrackValues(index=index, name=names[index] if names else None,
                        values=predictions[:, index].astype(float).tolist())
            for index in range(num_tracks)
        ],
    )
