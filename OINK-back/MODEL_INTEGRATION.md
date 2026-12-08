# 后端接入真实模型：代码与部署交接清单

本文描述目标流程：前端提交 DNA/FASTA → API 创建任务 → 模型工作进程预测 → 保存该任务的 `.npy` → API 按所选样本/组织读取并返回。当前代码仍是**五秒演示流程**，本文是接入真实模型时的修改清单，不表示模型已经连通。前端接口格式见 [`../OINK/API_HANDOFF.md`](../OINK/API_HANDOFF.md)。

## 1. 目标流程

```text
POST /api/jobs[/track|/3d]
  校验输入 → 生成 job_id → 保存输入和选择项 → 排队 → 立即返回 202
模型工作进程
  取任务 → 运行预测 → 写临时结果 → 校验形状/数值/metadata → 原子发布 → 更新状态
GET /api/jobs/{job_id}
  从持久任务记录读取 running/completed/failed，不再按时间猜测
GET /api/jobs/{job_id}/result、/heatmap/...、/download
  只读取该 job_id 的结果，并按提交时保存的样本/组织筛选
```

API 请求进程应尽快返回 `job_id`，不要在 HTTP 请求中等待数分钟的模型推理。模型工作进程可以与 API 分开部署，双方通过任务存储和共享结果目录衔接。

## 2. 应修改的文件

| 文件 | 目前做什么 | 接入模型时改什么 |
| --- | --- | --- |
| `app/api/routes/jobs.py` | 接收 Quick Start JSON 或 Track/3D 的 FASTA 文件，校验样本；结果接口读取示例数据 | 保留 URL、请求字段和响应结构；校验后把序列、选择项交给任务服务。`_completed_prediction()`、Hi-C 热图和下载接口改为读取该 `job_id` 的结果文件。|
| `app/services/jobs.py` | 用进程内 `_jobs` 保存任务；`_submit_model_to_server()` 是 `pass`；`get_demo_job()` 满五秒即完成 | 保存任务到持久存储、向工作进程提交任务、记录输入/输出路径和所选样本；由工作进程报告真实状态。替换五秒规则。|
| `app/services/sequences.py` | `load_example_tracks()` 固定读取 `example/merged_predictions.npy`，并把所有列转成 JSON | 增加按**任务结果路径**读取 `[bins, tracks]` 矩阵的函数，先按所选列切片，再转换为响应数据。FASTA 解析函数可保留。|
| `app/services/track_samples.py` | 从固定的 `metadata.json` 读取 `track_names` | 模型输出列顺序与这份文件一致时**无需修改**。保留其唯一性检查，并在读取每个任务结果时校验输出列数与名称数量一致。|
| `app/services/hic.py` | 固定读取 `example/all_tissues.npy` 和组织 JSON | 按任务路径读取 `[bin, bin, tissue]`；用该模型对应的组织顺序筛选，并提供热图大小、单组织矩阵及下载内容。|
| `app/schemas/jobs.py`、`app/schemas/sequences.py` | 已支持 `running/completed/failed`；Track 响应模型仍叫 `ExampleTracksResponse`，结果默认 `matches_submitted_sequence=false` | 将失败状态与错误信息持久保存；真实结果应标记与提交序列对应。可把示例命名改成中性命名。|
| `app/config.py` | 指向固定 `example/` 文件 | 配置持久任务库、任务根目录、模型服务地址/队列、输出文件名等；不再把固定示例路径用于任务结果。|
| `Dockerfile`、`../compose.yaml` | 仅用于目前这套演示环境的 Docker 部署 | 若新团队自行配置运行环境，可忽略这两个文件；按其部署方式确保模型任务能写入结果，且 API 能读取对应 `job_id` 的结果。|

当前健康检查和 `app/main.py` 的 `/api` 路由前缀通常无需改。

## 3. 提交任务与状态

建议每个任务保存至少：`job_id`、任务类型（quick/track/hic）、提交时间、状态、输入 FASTA 路径、所选样本或组织、输出文件路径、错误信息。不要仅保存在 Python 进程内的字典：API 重启或使用多个 worker 后必须仍能查询。

当前对前端只返回 `running → completed`，出错返回 `failed`；排队阶段也返回 `running`。**只有模型退出成功、结果文件完全写好并通过校验后，才能设为 `completed`。** 写结果时可先写临时文件，再原子重命名，避免 API 读到半写入的 `.npy`。失败要记录错误。前端 `JobWaitingPage.vue` 收到 `failed` 后会停止轮询和计时，并提示用户重新尝试。

任务目录示例（实际位置由部署配置决定）：

```text
/data/oink/jobs/{job_id}/
  input.fa
  track_predictions.npy       # Track/Quick Start 任务
  hic_predictions.npy         # 3D 任务
  hic_metadata.json           # 与输出组织轴一致
```

以上是目标目录示意，并非现有程序会自动生成的文件。模型命令及其参数应写在**模型工作进程**中，`_submit_model_to_server()` 负责交任务，不应把耗时推理直接放在 FastAPI 路由函数里。

## 4. Track：读 `.npy` 后按选择项筛选

当前 API 使用的样本名来自固定的 `example/metadata.json` 的 `track_names`。既然真实模型也沿用相同列顺序，`app/services/track_samples.py` 可原样保留，每个任务也不需要单独生成 Track metadata。模型输出为 `[bins, tracks]` 时必须保证 **第 `i` 列对应 `track_names[i]`**；读取每个任务结果时仍校验 `len(track_names) == array.shape[1]`、数值类型和有限值。如果未来模型改变列数或顺序，再同步更新这份 metadata 和前端样本列表。

提交 `/api/jobs/track` 时仍按当前方式检查选择项：至少一个、无重复、都属于该模型的样本目录，并把**选择顺序**随任务保存。任务完成后：

```python
array = np.load(job_output_path, mmap_mode="r", allow_pickle=False)
name_to_index = {name: i for i, name in enumerate(track_names)}
selected_indices = [name_to_index[name] for name in job.selected_samples]
# 只把所选列转换为 JSON/CSV；index 保持原始列号，name 保持原始样本名。
selected_tracks = [array[:, i] for i in selected_indices]
```

Quick Start 没有样本选择项，可以返回全部列；结果页会默认显示前五条。Track 任务只返回提交时选中的列，结果页默认显示这些列。现在的 `_completed_prediction()` **先把全部列转换成 JSON 再筛选**，真实长序列时应调整为先切列再序列化，避免不必要的内存和响应体开销。CSV 下载也应使用同一任务输出与所选列，避免图表和下载内容不一致。

`result_kind` 继续使用 `all_tracks`、`selected_tracks`、`selected_hic`，除非与前端共同修改接口约定。

## 5. Hi-C：按任务结果读取组织矩阵

当前矩阵为 `[bin, bin, tissue]`，组织名到第三轴索引的映射来自示例组织 JSON。真实模型输出也要有明确的组织顺序，不能仅按前端显示顺序猜测。提交时仍校验组织至少一个、无重复、均存在，并保存选择顺序。

结果接口返回每个所选组织的 `{tissue, size, data_url}`；`GET /api/jobs/{job_id}/heatmap/{tissue}` 再从**该任务**的 `.npy` 取出一个二维矩阵，按行发送小端 `float32` 字节。`size * size * 4` 必须等于响应字节数。NPZ 下载也应取同一个任务的所选组织。

当前前端 3D 页要求 FASTA **恰好 1,048,576 bp**，对应 Hi-C 配置中的 `input_seq_len`。后端现在仍按 Track 的宽范围（32,768–10,000,000 bp）校验；接入真实模型前应把 3D 后端校验改成精确长度。若以后换 checkpoint，以所用 checkpoint 的配置为准同步修改前后端。

## 6. Quick Start 示例文件

首页输入框初始为空，不会自动提交默认序列。可下载的示例文件位于前端 `public/examples/Example.fa`，长度 165,600 bp，满足 Quick Start 的输入范围；构建后由 Nginx 作为 `/examples/Example.fa` 静态文件提供。用户需要自行上传或粘贴序列，后端只会收到 FASTA 字符串，没有示例标记。更换示例文件后须重新构建并上传前端 `dist/`，无需修改后端 API。当前后端仍以预计算结果演示任务流程；接入真实推理时应根据每个任务的实际输入生成结果。

3D 页有独立的 `public/examples/Hic_Example.fa`，恰好 1,048,576 bp；该文件不能作为首页 Quick Start 示例，因为超过其 200,000 bp 上限。两个文件均随前端 `dist/` 部署，不参与后端任务状态或样本选择逻辑。

## 7. 部署与验收

`Dockerfile` 和 `../compose.yaml` 只是现有演示网站使用的环境配置。若新团队不使用 Docker，可以忽略它们，不影响前端 API 契约。无论采用什么部署方式，模型工作进程与 API 都需要明确的任务提交方式，以及按 `job_id` 关联的结果存储；共用目录时要确认读写权限和清理策略，使用对象存储时要确认 API 能读取结果。

完成接入后，至少逐项验证：

1. 提交 Track/Hi-C 后立即得到 `job_id`；刷新页面和重启 API 后仍能查询该任务。
2. 模型实际未完成时状态保持 `running`，失败时返回 `failed`，成功且结果文件可读后才返回 `completed`。
3. 两个不同输入任务返回各自的 `.npy` 结果，不会误读固定示例文件或别的任务结果。
4. Track 名称和列索引严格对应；只返回所选样本，顺序与选择一致；图表和 CSV 数值一致。
5. Hi-C 组织名和第三轴对应；热图二进制尺寸正确；下载 NPZ 与热图数值一致。
6. 3D 非 1,048,576 bp 输入由前后端一致拒绝；Quick Start 空输入和范围外序列由前后端一致拒绝。
