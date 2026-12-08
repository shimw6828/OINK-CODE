"""Track column labels from the metadata beside the prediction array."""

import json

from app.config import track_file


def load_track_names() -> tuple[str, ...]:
    # 真实模型沿用同一列顺序时，继续使用这份固定 metadata.json，无需为每个任务生成样本目录。
    # 读取任务结果时仍须校验 .npy 列数等于 track_names 数量，且第 i 列对应第 i 个名称。
    metadata_path = track_file().with_name("metadata.json")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    names = metadata.get("track_names")
    if (not isinstance(names, list) or not names
            or any(not isinstance(name, str) or not name.strip() for name in names)
            or len(names) != len(set(names))):
        raise ValueError("metadata.json must contain a nonempty, unique track_names list.")
    return tuple(names)
