"""Small runtime settings for the API layer."""

import os
from pathlib import Path


# 部署真实模型时：此窗口长度必须与实际使用的 checkpoint 保持一致。
MODEL_WINDOW_BP = 32_768
# 以下是演示结果路径。真实任务应按 job_id 记录各自的输出路径，并配置可写任务目录。
DEFAULT_TRACK_FILE = Path(__file__).resolve().parents[1] / "example" / "merged_predictions.npy"
DEFAULT_HIC_FILE = Path(__file__).resolve().parents[1] / "example" / "all_tissues.npy"


def track_file() -> Path:
    """Allow the precomputed track file to be relocated on the server."""
    return Path(os.getenv("OINK_TRACK_FILE", str(DEFAULT_TRACK_FILE))).expanduser()


def hic_file() -> Path:
    return Path(os.getenv("OINK_HIC_FILE", str(DEFAULT_HIC_FILE))).expanduser()

DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
)


def cors_origins() -> list[str]:
    """Read a comma-separated list of allowed frontend origins."""
    raw = os.getenv("OINK_CORS_ORIGINS", "")
    if not raw.strip():
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]
