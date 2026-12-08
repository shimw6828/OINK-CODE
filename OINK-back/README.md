# OINK API

OINK 网站的 FastAPI 后端骨架。目前包含健康检查、DNA 序列检查，以及读取预计算 Track 和 Hi-C 矩阵的接口；尚未连接实时推理模型。

接入实际模型预测及部署时需要修改的代码，见 [模型接入清单](MODEL_INTEGRATION.md)；前端请求与响应格式见 [前端 API 对接说明](../OINK/API_HANDOFF.md)。

## Docker Compose 部署后更新

项目根目录 `compose.yaml` 将服务器上的 `/public/yxzhao/oink/OINK-back/` 整个目录只读挂载到 API 容器的 `/app/`。修改其中的 `app/` 代码或 `example/` 数据后，在项目根目录运行 `docker compose restart api`，新代码或示例数据会随进程重启加载；不必重新构建镜像。不要只在容器内部编辑文件。

修改 `pyproject.toml`、`Dockerfile` 或 Python 依赖时，仍需运行 `docker compose up -d --build api` 重新构建。首次添加挂载配置后也需运行一次 `docker compose up -d api`，使 Compose 重建容器并应用新挂载。服务器上的挂载源目录必须存在，且包含 `app/`、`example/` 和 `pyproject.toml`。本地使用这份 Compose 时，需将挂载源路径改为本地的 `OINK-back/` 目录。

## 本地启动（PowerShell）

API 骨架支持 Python 3.10 及以上。在本目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

如需与现有模型项目共用 Python 环境，建议改用 Python 3.10 或 3.11 创建虚拟环境；当前 API 示例本身在 Python 3.12 下也可运行。启动后访问 [Swagger 文档](http://127.0.0.1:8000/docs) 或 [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)。

## 已有接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| GET | `/api/health` | 检查 API 进程是否可用；不代表模型已就绪 |
| POST | `/api/sequences/inspect` | 示例接口：检查一条原始 DNA 或 FASTA 序列，返回碱基统计、GC 比例及是否符合 32,768 bp 模型窗口 |
| GET | `/api/sequences/example-tracks` | 一次返回 `example/merged_predictions.npy` 中对应示例序列的全部 track |
| POST | `/api/jobs` | 提交演示任务，立即返回任务编号和运行状态 |
| POST | `/api/jobs/track` | multipart 提交单条 FASTA 文件与重复的 `samples` 字段；完成后只返回所选 Track |
| POST | `/api/jobs/3d` | multipart 提交单条 FASTA 文件与重复的 `tissues` 字段；完成后返回所选组织的 Hi-C 矩阵入口 |
| GET | `/api/jobs/{job_id}` | 查询任务状态；约 5 秒后变为 `completed` |
| GET | `/api/jobs/{job_id}/result` | 完成后返回任务结果；Track 任务包含所选样本，3D 任务包含所选组织的矩阵地址；运行中返回 HTTP 409 |
| GET | `/api/jobs/{job_id}/heatmap/{tissue}` | 读取该 3D 任务所选组织的 float32 Hi-C 矩阵，运行中返回 HTTP 409 |
| GET | `/api/jobs/{job_id}/download` | Track 任务下载 CSV；3D 任务下载含所选组织矩阵的 NPZ；运行中返回 HTTP 409 |

示例请求：

```powershell
$body = @{ fasta = ">example`nACGTNAC" } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/sequences/inspect -Method Post -ContentType 'application/json' -Body $body
```

也可以在 `/docs` 中直接试发请求。接口只接受单条序列，允许 `A/C/G/T/N`（不区分大小写），非法输入返回 HTTP 422。

预计算文件的数组维度为 `[bin, track]`，当前文件包含 3125 个 bin 和 58 条 track。读取接口一次返回 `sequence_id`、`num_bins`、`num_tracks`、可选的 `bin_size_bp`，以及 `tracks: [{index, name, values}]`。数量从文件形状动态获取，不固定为 58。Track 名称按同目录 `metadata.json` 的 `track_names` 数组顺序读取，并校验数量与 `.npy` 的列数一致。当前不返回参考基因组坐标。它返回的是固定示例序列的结果，与任意新提交的 DNA 序列无关。部署到其他位置时可用 `OINK_TRACK_FILE` 环境变量指定 `.npy` 文件绝对路径，并将对应 `metadata.json` 放在同一目录。

当前任务接口仅用于测试前端的异步等待流程：收到序列后记录任务，约 5 秒后开放预计算结果，不运行模型；结果的 `matches_submitted_sequence` 为 `false`。任务保存在当前 API 进程内存中，重启服务或使用多个 worker 后无法跨进程查询。接入真实推理前应换成持久化任务存储与后台 worker。前端开发服务器已将 `/api` 代理到 `127.0.0.1:8000`；实际部署时需配置同源反向代理，或设置 `VITE_API_BASE_URL` 指向后端 API。

下载的 CSV 每行对应一个序列内 bin。首列 `bin_index` 从 0 开始，其余列是每条 Track 的预测值；列数从结果动态生成。有 Track 名称时列名为 `track_序号__名称`，否则为 `track_序号`。这里不提供参考基因组坐标，因为输入可以是任意 DNA 序列。

Track 任务使用 `example/merged_predictions.npy` 的 58 列作为临时结果，列名及顺序以同目录 `metadata.json` 的 `track_names` 为准；前端样本列表与其保持一致。当前仍不运行真实推理，提交的序列只用于格式与长度检查。上传文件需小于 10 MiB，序列长度严格在 32,768 与 10,000,000 bp 之间。

3D 任务使用 `example/all_tissues.npy` 的 `[bin, bin, tissue]` 数组作为临时 Hi-C 结果。当前示例维度为 `512 × 512 × 12`，组织与第三轴的对应关系读取同目录 `hic_mcool_uris_pig_all_tissues_precal.json` 的 `tissue_id`。该示例只包含 Hi-C，没有 ChIA-PET。每个热图接口返回按行排列的小端 float32 原始数值，矩阵边长见 `/result` 中的 `size`；前端以 Canvas 绘图，所有组织共用 −1 至 6 的色标，超出范围的数值在显示时截断，不修改下载的原始数值。下载的 NPZ 以组织名作为数组键。提交的序列目前只作格式与长度检查，结果仍来自固定示例文件。部署时可用 `OINK_HIC_FILE` 指向 `.npy`，并将对应组织 JSON 放在同一目录。

## 前端连接与跨域

本地默认允许 `http://127.0.0.1:5173` 和 `http://localhost:5173` 的前端请求。使用其他前端地址时，在启动前设置允许来源，多个地址以英文逗号分隔：

```powershell
$env:OINK_CORS_ORIGINS = 'http://localhost:5173,http://localhost:3000'
```

前端请求基地址可配置为 `http://127.0.0.1:8000/api`。联调时请通过本地 Web 服务器打开前端，而不是直接打开 `file://` 页面。

## 测试与后续接模型

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

后续可以在 `app/api/routes/` 增加预测任务路由，在 `app/services/` 增加模型适配与任务管理逻辑，并为任务状态和结果定义独立的请求/响应模型。实际推理耗时较长时，适合采用“提交任务 → 查询状态 → 获取结果”的接口形式。默认样本命中预计算结果与用户自定义序列触发推理应在服务层明确区分。
