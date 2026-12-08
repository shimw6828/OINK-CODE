import csv
from io import BytesIO, StringIO

import numpy as np

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response, StreamingResponse

from app.schemas.jobs import HiCHeatmap, JobResult, JobStatus, JobSubmission
from app.schemas.sequences import ExampleTracksResponse
from app.services.hic import hic_matrix_size, load_hic_catalog, load_hic_matrix
from app.services.jobs import get_demo_job, get_job_kind, get_job_samples, submit_demo_job, submit_hic_job, submit_track_job
from app.services.sequences import load_example_tracks, parse_single_fasta
from app.services.track_samples import load_track_names

router = APIRouter()
MAX_TRACK_FILE_BYTES = 10 * 1024 * 1024
MIN_TRACK_BASES = 32_768
MAX_TRACK_BASES = 10_000_000


@router.post("", response_model=JobStatus, status_code=202)
async def submit_job(payload: JobSubmission) -> JobStatus:
    try:
        return submit_demo_job(payload.fasta)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/track", response_model=JobStatus, status_code=202)
async def submit_track_prediction(
    file: UploadFile = File(...), samples: list[str] = Form(...)
) -> JobStatus:
    try:
        sample_names = load_track_names()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Track metadata is unavailable.") from exc
    if not samples or len(samples) != len(set(samples)) or any(sample not in sample_names for sample in samples):
        raise HTTPException(status_code=422, detail="Select one or more distinct, known track samples.")
    sequence = await _read_input_fasta(file)
    return submit_track_job(sequence, samples)


@router.post("/3d", response_model=JobStatus, status_code=202)
async def submit_hic_prediction(
    file: UploadFile = File(...), tissues: list[str] = Form(...)
) -> JobStatus:
    try:
        catalog = load_hic_catalog()
    except (FileNotFoundError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=503, detail="Hi-C tissue metadata is unavailable.") from exc
    if not tissues or len(tissues) != len(set(tissues)) or any(tissue not in catalog for tissue in tissues):
        raise HTTPException(status_code=422, detail="Select one or more distinct, known Hi-C tissues.")
    sequence = await _read_input_fasta(file)
    return submit_hic_job(sequence, tissues)


async def _read_input_fasta(file: UploadFile) -> str:
    # 部署真实模型时：保留输入校验，并将序列交给任务服务持久保存；3D 任务还需在后端校验精确长度。
    if not file.filename or not file.filename.lower().endswith((".fa", ".fasta")):
        raise HTTPException(status_code=422, detail="Upload a .fa or .fasta file.")
    content = await file.read(MAX_TRACK_FILE_BYTES)
    if len(content) >= MAX_TRACK_FILE_BYTES or await file.read(1):
        raise HTTPException(status_code=413, detail="The FASTA file must be smaller than 10 MiB.")
    try:
        bases = parse_single_fasta(content.decode("ascii"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Invalid single-record DNA FASTA file.") from exc
    if not MIN_TRACK_BASES < len(bases) < MAX_TRACK_BASES:
        raise HTTPException(status_code=422, detail="Sequence length must be between 32,768 and 10,000,000 bp (exclusive).")
    return bases


@router.get("/{job_id}", response_model=JobStatus)
async def job_status(job_id: str) -> JobStatus:
    # 部署真实模型时：这里应返回任务存储中的真实状态，不再调用五秒演示状态函数。
    try:
        return get_demo_job(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found.") from exc


@router.get("/{job_id}/result", response_model=JobResult)
async def job_result(job_id: str) -> JobResult:
    # 部署真实模型时：根据 job_id 找到该任务的输出文件；不要继续读取全站共用的示例文件。
    _completed_job(job_id)
    if get_job_kind(job_id) == "hic":
        try:
            size = hic_matrix_size()
        except (FileNotFoundError, ValueError) as exc:
            raise HTTPException(status_code=503, detail="The Hi-C example result is unavailable.") from exc
        heatmaps = [
            HiCHeatmap(tissue=tissue, size=size, data_url=f"/api/jobs/{job_id}/heatmap/{tissue}")
            for tissue in get_job_samples(job_id)
        ]
        return JobResult(job_id=job_id, result_kind="selected_hic", heatmaps=heatmaps)
    prediction = _completed_prediction(job_id)
    kind = "selected_tracks" if get_job_samples(job_id) else "all_tracks"
    return JobResult(job_id=job_id, result_kind=kind, prediction=prediction)


@router.get("/{job_id}/download")
async def download_job_result(job_id: str) -> StreamingResponse:
    # 部署真实模型时：从该 job_id 的输出生成 CSV/NPZ，并与结果页使用相同的样本/组织筛选。
    _completed_job(job_id)
    if get_job_kind(job_id) == "hic":
        try:
            matrices = {tissue: load_hic_matrix(tissue) for tissue in get_job_samples(job_id)}
        except (FileNotFoundError, ValueError, KeyError) as exc:
            raise HTTPException(status_code=503, detail="The Hi-C example result is unavailable.") from exc
        buffer = BytesIO()
        np.savez_compressed(buffer, **matrices)
        buffer.seek(0)
        return StreamingResponse(
            buffer, media_type="application/octet-stream",
            headers={"Content-Disposition": f'attachment; filename="oink_hic_{job_id}.npz"'},
        )
    prediction = _completed_prediction(job_id)
    return StreamingResponse(
        _csv_rows(prediction),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="oink_tracks_{job_id}.csv"'},
    )


@router.get("/{job_id}/heatmap/{tissue}")
async def job_heatmap(job_id: str, tissue: str) -> Response:
    # 部署真实模型时：从该 job_id 的 Hi-C 输出中取所选组织，保持小端 float32 二进制响应格式。
    _completed_job(job_id)
    if get_job_kind(job_id) != "hic" or tissue not in get_job_samples(job_id):
        raise HTTPException(status_code=404, detail="Hi-C tissue not found for this job.")
    try:
        matrix = load_hic_matrix(tissue)
    except (FileNotFoundError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=503, detail="The Hi-C example result is unavailable.") from exc
    return Response(
        content=matrix.astype("<f4", copy=False).tobytes(),
        media_type="application/octet-stream",
        headers={"Cache-Control": "private, max-age=3600"},
    )


def _completed_prediction(job_id: str) -> ExampleTracksResponse:
    # 部署真实模型时：读取该 job_id 生成的 Track .npy。
    # 用 metadata 中的 track_names 找到用户所选样本对应的列索引，
    # 按用户提交的顺序取出这些列，再转换为 JSON 返回。
    # 不要先将全部 Track 转为 JSON 后再筛选，以免长序列任务占用过多内存。
    _completed_job(job_id)
    if get_job_kind(job_id) == "hic":
        raise HTTPException(status_code=404, detail="This job has a Hi-C result.")
    try:
        prediction = load_example_tracks()
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="The precomputed example result is unavailable.") from exc
    selected_samples = get_job_samples(job_id)
    if not selected_samples:
        return prediction
    names = tuple(track.name for track in prediction.tracks)
    if any(name is None for name in names):
        raise HTTPException(status_code=503, detail="The example track file does not match the sample catalog.")
    sample_index = {name: index for index, name in enumerate(names)}
    if any(name not in sample_index for name in selected_samples):
        raise HTTPException(status_code=503, detail="The sample catalog changed after job submission.")
    chosen = [prediction.tracks[sample_index[name]] for name in selected_samples]
    return prediction.model_copy(update={"num_tracks": len(chosen), "tracks": chosen})


def _completed_job(job_id: str) -> None:
    # 部署真实模型时：查询真实状态；运行中返回 409，失败时返回明确错误，成功后才允许读结果。
    try:
        status = get_demo_job(job_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Job not found.") from exc
    if status.status == "failed":
        raise HTTPException(status_code=409, detail="Job failed.")
    if status.status != "completed":
        raise HTTPException(status_code=409, detail="Job is still running.")


def _csv_rows(prediction: ExampleTracksResponse):
    buffer = StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["bin_index", *[
        f"track_{track.index + 1}__{track.name.strip()}" if track.name and track.name.strip() else f"track_{track.index + 1}"
        for track in prediction.tracks
    ]])
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    for bin_index in range(prediction.num_bins):
        writer.writerow([bin_index, *(track.values[bin_index] for track in prediction.tracks)])
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
