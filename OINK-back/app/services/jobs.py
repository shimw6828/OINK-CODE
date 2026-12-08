"""Short-lived in-memory jobs for the five-second demo workflow."""

from dataclasses import dataclass
from threading import Lock
from time import monotonic
from uuid import uuid4

from app.schemas.jobs import JobStatus
from app.services.sequences import parse_single_fasta

DEMO_DELAY_SECONDS = 5


@dataclass
class DemoJob:
    started_at: float
    selected_samples: tuple[str, ...] = ()
    kind: str = "quick"
    failed: bool = False


_jobs: dict[str, DemoJob] = {}
_lock = Lock()


def _submit_model_to_server(
    job_id: str, sequence: str, kind: str, selected_targets: tuple[str, ...]
) -> None:
    # 部署真实模型时：在这里将 job_id、DNA 序列、任务类型和所选样本/组织提交给模型工作进程。
    # 可使用任务队列或模型服务接口；先持久保存输入和任务记录，再异步执行，不要让 HTTP 请求等待推理结束。
    # 工作进程应按 job_id 保存输出文件，确认结果完整后更新任务状态；当前 pass 不会运行模型。
    pass


def submit_demo_job(fasta: str) -> JobStatus:
    bases = parse_single_fasta(fasta)
    job_id = str(uuid4())
    with _lock:
        _jobs[job_id] = DemoJob(started_at=monotonic())
    _submit_model_to_server(job_id, bases, "quick", ())
    return get_demo_job(job_id)


def submit_track_job(sequence: str, selected_samples: list[str]) -> JobStatus:
    job_id = str(uuid4())
    with _lock:
        _jobs[job_id] = DemoJob(started_at=monotonic(), selected_samples=tuple(selected_samples), kind="track")
    _submit_model_to_server(job_id, sequence, "track", tuple(selected_samples))
    return get_demo_job(job_id)


def submit_hic_job(sequence: str, selected_tissues: list[str]) -> JobStatus:
    job_id = str(uuid4())
    with _lock:
        _jobs[job_id] = DemoJob(started_at=monotonic(), selected_samples=tuple(selected_tissues), kind="hic")
    _submit_model_to_server(job_id, sequence, "hic", tuple(selected_tissues))
    return get_demo_job(job_id)


def get_job_kind(job_id: str) -> str:
    with _lock:
        job = _jobs.get(job_id)
    if job is None:
        raise KeyError(job_id)
    return job.kind


def get_job_samples(job_id: str) -> tuple[str, ...]:
    with _lock:
        job = _jobs.get(job_id)
    if job is None:
        raise KeyError(job_id)
    return job.selected_samples


def mark_job_failed(job_id: str) -> None:
    # 模型工作进程报告失败时调用；真实部署时应将失败状态写入持久任务存储。
    with _lock:
        if job_id not in _jobs:
            raise KeyError(job_id)
        _jobs[job_id].failed = True


def get_demo_job(job_id: str) -> JobStatus:
    # 部署真实模型时：改为按 job_id 从持久存储读取运行、完成或失败状态。
    # 只有模型成功退出且结果文件已完整保存，才能返回 completed；失败时应记录错误供前端展示。
    # 下方“满五秒即完成”只是演示逻辑，不能用于判断真实推理是否完成。
    with _lock:
        job = _jobs.get(job_id)
    if job is None:
        raise KeyError(job_id)
    elapsed = max(0.0, monotonic() - job.started_at)
    status = "failed" if job.failed else "completed" if elapsed >= DEMO_DELAY_SECONDS else "running"
    return JobStatus(
        job_id=job_id,
        status=status,
        elapsed_seconds=round(elapsed, 2),
        result_url=f"/api/jobs/{job_id}/result" if status == "completed" else None,
    )
