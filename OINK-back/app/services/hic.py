"""Read the precomputed Hi-C matrices and their tissue order."""

import json

import numpy as np

from app.config import hic_file


def load_hic_catalog() -> dict[str, int]:
    # 部署真实模型时：组织名与第三轴的映射应来自该模型的元数据，不能依赖固定示例 JSON。
    path = hic_file().with_name("hic_mcool_uris_pig_all_tissues_precal.json")
    metadata = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or not metadata:
        raise ValueError("Hi-C metadata must contain tissue entries.")
    catalog = {name: entry["tissue_id"] for name, entry in metadata.items()}
    if (any(not isinstance(name, str) or not isinstance(index, int) or index < 0
            for name, index in catalog.items()) or len(set(catalog.values())) != len(catalog)):
        raise ValueError("Hi-C metadata contains invalid tissue IDs.")
    return catalog


def load_hic_matrix(tissue: str) -> np.ndarray:
    # 部署真实模型时：增加 job_id/输出路径参数，读取该任务的 [bin, bin, tissue] 结果。
    # 按组织名找到第三轴索引后，仅取对应矩阵；热图和 NPZ 下载应共用同一份任务结果。
    catalog = load_hic_catalog()
    index = catalog[tissue]
    data = np.load(hic_file(), mmap_mode="r", allow_pickle=False)
    if data.ndim != 3 or data.shape[0] != data.shape[1] or data.shape[2] != len(catalog):
        raise ValueError("Hi-C file must have shape [bin, bin, tissue].")
    if set(catalog.values()) != set(range(data.shape[2])):
        raise ValueError("Hi-C tissue IDs do not cover every matrix.")
    matrix = np.asarray(data[:, :, index], dtype=np.float32)
    if not np.isfinite(matrix).all():
        raise ValueError("Hi-C matrix contains non-finite values.")
    return matrix


def hic_matrix_size() -> int:
    catalog = load_hic_catalog()
    data = np.load(hic_file(), mmap_mode="r", allow_pickle=False)
    if data.ndim != 3 or data.shape[0] != data.shape[1] or data.shape[2] != len(catalog):
        raise ValueError("Hi-C file must have shape [bin, bin, tissue].")
    return data.shape[0]
