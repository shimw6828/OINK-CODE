# OINK 前端 API 对接说明

本文按当前前端代码整理，供实现新 API 服务时逐项核对。前端的请求封装统一位于 [`src/data/jobs.js`](src/data/jobs.js)；下面的路径均以 `/api` 开头，没有 `/v1`。

## 1. 请求入口与页面流程

默认 API 前缀是同源的 `/api`。构建前也可通过 `VITE_API_BASE_URL` 指定其他前缀；这是 Vite 的**构建时**变量。开发服务器的代理见 `vite.config.js`，正式部署的 `/api` 代理见 `nginx.conf`。

```text
首页 / Track / 3D 提交任务 → 获得 job_id → 等待页每秒查询状态
→ status == completed → 结果页请求结果 → 绘图 / 请求矩阵 / 下载
```

| 前端入口 | 使用的函数与文件 | 后端路径 |
| --- | --- | --- |
| 首页 Quick Start | `submitJob()`：`src/pages/HomePage.vue` → `src/data/jobs.js` | `POST /api/jobs` |
| Track、3D 提交表单 | `submitTrackJob()` / `submitHiCJob()`：`src/components/PredictionForm.vue` → `src/data/jobs.js` | `POST /api/jobs/track`、`POST /api/jobs/3d` |
| 等待页 | `getJob()`：`src/pages/JobWaitingPage.vue` → `src/data/jobs.js` | `GET /api/jobs/{job_id}` |
| 结果页 | `getJobResult()`：`src/pages/JobResultPage.vue` → `src/data/jobs.js` | `GET /api/jobs/{job_id}/result` |
| Hi-C 热图 | `getHiCMatrix()`：`src/components/HiCHeatmap.vue` → `src/data/jobs.js` | 结果对象中的 `data_url`，当前为 `GET /api/jobs/{job_id}/heatmap/{tissue}` |
| 下载按钮 | `jobDownloadUrl()`：`src/pages/JobResultPage.vue` → `src/data/jobs.js` | `GET /api/jobs/{job_id}/download` |

提交成功后，前端用响应中的 `job_id` 跳转等待页。等待页约每秒轮询一次；收到 `completed` 后跳转结果页。`elapsed_seconds` 用于显示已用时间，`result_url` 当前没有被前端读取。

## 2. 提交接口

### 2.1 Quick Start：`POST /api/jobs`

`Content-Type: application/json`：

```json
{
  "fasta": ">sequence\nACGT..."
}
```

前端只提交 FASTA **字符串**，不提交 `mode` 字段。首页输入框初始为空；用户必须输入或上传序列才能提交。前端要求序列严格大于 32,768 bp、严格小于 200,000 bp。当前演示后端只校验 FASTA 格式；接入真实模型时，后端也应执行相同的长度校验。

### 2.2 Track：`POST /api/jobs/track`

`multipart/form-data`，包含一个 `file`（`.fa` 或 `.fasta`）和一个或多个同名 `samples` 字段。例如：

```bash
curl -F 'file=@sequence.fa' -F 'samples=ATAC_LW_Liver' -F 'samples=H3K27ac_LW_Liver' http://127.0.0.1:8303/api/jobs/track
```

即使用户直接在输入框输入序列，前端也会创建名为 `sequence.fa` 的文件再提交。样本名来自 `src/data/samples.js`，应与后端接受的名称完全一致。当前前后端都限制文件小于 10 MiB、序列严格在 32,768 与 10,000,000 bp 之间。

### 2.3 3D：`POST /api/jobs/3d`

同样是 `multipart/form-data`，但选择项字段为重复的 `tissues`：

```bash
curl -F 'file=@sequence.fa' -F 'tissues=Liver' -F 'tissues=Intestine' http://127.0.0.1:8303/api/jobs/3d
```

可选组织名来自 `src/data/samples.js`；页面中的 `Intestinal` 提交为 `Intestine`。3D 页面在前端要求序列**恰好 1,048,576 bp**，依据 Hi-C 模型配置的 `input_seq_len`；文件仍须小于 10 MiB。当前演示后端尚未实施这个固定长度校验，新模型服务也应在后端校验。`FormData` 的 `Content-Type` 和 boundary 由浏览器自动设置。

### 2.4 三种提交接口的响应

成功时返回 HTTP `202` 和同一种 JSON 结构：

```json
{
  "job_id": "c7b5e863-0a6e-4b75-b3b5-7d2c42da9ec7",
  "status": "running",
  "elapsed_seconds": 0.0,
  "result_url": null
}
```

`job_id` 必须稳定且可用于后续状态、结果和下载请求。错误响应当前由前端按 HTTP 状态处理；JSON 中的 `detail` 可提供错误描述。

## 3. 查询任务状态：`GET /api/jobs/{job_id}`

返回与提交接口相同的状态结构。`status` 可为 `running`、`completed` 或 `failed`：

```json
{
  "job_id": "c7b5e863-0a6e-4b75-b3b5-7d2c42da9ec7",
  "status": "completed",
  "elapsed_seconds": 47.2,
  "result_url": "/api/jobs/c7b5e863-0a6e-4b75-b3b5-7d2c42da9ec7/result"
}
```

对于真实模型，只有结果文件已准备好、可以从结果接口读取时才应返回 `completed`。前端认识 `running`、`completed`、`failed`：收到 `failed` 后停止轮询和计时，显示“任务失败，请重新尝试”。当前没有单独的 `queued` 状态，排队阶段也返回 `running`。如果以后增加取消或进度状态，需同步修改 `JobWaitingPage.vue`。任务状态应按 `job_id` 持久保存，避免 API 重启后丢失。

## 4. 获取结果：`GET /api/jobs/{job_id}/result`

结果页根据 `result_kind` 决定显示 Track 图还是 Hi-C 热图。当前接受的值为：

| `result_kind` | 前端行为 |
| --- | --- |
| `all_tracks` | Track 结果；默认选中前五条图 |
| `selected_tracks` | Track 结果；默认显示响应中的全部 Track |
| `selected_hic` | Hi-C 结果；默认显示响应中的全部组织 |

这些值是前后端约定的结果类型。若之后改名，需要同时修改 `src/pages/JobResultPage.vue` 的判断条件。

### 4.1 Track 结果结构

```json
{
  "job_id": "任务编号",
  "result_kind": "selected_tracks",
  "matches_submitted_sequence": false,
  "prediction": {
    "sequence_id": "序列编号",
    "num_tracks": 2,
    "num_bins": 3,
    "bin_size_bp": 128,
    "tracks": [
      {"index": 0, "name": "ATAC_LW_Liver", "values": [0.1, 0.2, 0.3]},
      {"index": 1, "name": "H3K27ac_LW_Liver", "values": [0.4, 0.5, 0.6]}
    ]
  },
  "heatmaps": null
}
```

`values` 是沿输入序列各 bin 的数值，长度应等于 `num_bins`。`index` 是稳定且互不重复的 Track 标识，前端用它维护选择状态；`name` 用于图表标题。`num_tracks` 和数组长度应一致，不要求固定 58 条。`bin_size_bp` 可为 `null`。当前演示后端对 Track 页面只返回提交时所选样本；Quick Start 则返回全部示例 Track。

### 4.2 Hi-C 结果结构

```json
{
  "job_id": "任务编号",
  "result_kind": "selected_hic",
  "matches_submitted_sequence": false,
  "prediction": null,
  "heatmaps": [
    {"tissue": "Liver", "size": 512, "data_url": "/api/jobs/任务编号/heatmap/Liver"},
    {"tissue": "Intestine", "size": 512, "data_url": "/api/jobs/任务编号/heatmap/Intestine"}
  ]
}
```

`heatmaps` 可以只给出元数据，不必把完整矩阵塞进这个 JSON。前端随后对每个可见组织的 `data_url` 请求矩阵。`data_url` 目前应是以 `/api/` 开头的路径，且与前端 API 基地址处于同一服务来源。

## 5. Hi-C 矩阵：`GET /api/jobs/{job_id}/heatmap/{tissue}`

响应体是**无文件头的二进制原始矩阵**，不是 JSON、图片或 `.npy` 文件。要求：

- `size × size` 个 `float32` 数值；响应字节数必须等于 `size * size * 4`。
- 小端字节序，按行排列，`matrix[y, x]` 对应第 `y * size + x` 个数。
- 前端用 `Float32Array(arrayBuffer)` 读取并在 Canvas 绘制。

当前前端的色标显示范围按约 −1 到 6 绘制；超出范围的数值只在显示时截断，不应改动原始预测数据。矩阵处理代码见 `src/components/HiCHeatmap.vue`。

## 6. 下载：`GET /api/jobs/{job_id}/download`

结果页把这个 URL 放进普通 `<a href>` 下载链接。当前后端按任务类型返回：

- Track：`text/csv; charset=utf-8`。首列为 `bin_index`，其余列是 Track 预测值；每行对应一个 bin。当前 Track 任务的 CSV 只包含提交时所选样本。
- 3D：`application/octet-stream`，内容为 NPZ，按组织名保存矩阵。

建议设置 `Content-Disposition: attachment; filename="..."`。如果之后决定在浏览器生成 CSV/NPZ，需要修改 `src/data/jobs.js` 和结果页的下载逻辑；当前前端仍依赖这个接口。

## 7. 其他接口与静态数据

后端还提供 `GET /api/health`、`POST /api/sequences/inspect` 和 `GET /api/sequences/example-tracks`，但当前主要页面的任务流程**不调用**后两个接口。首页的示例下载链接指向前端静态文件 `/examples/Example.fa`，3D 页的示例下载链接指向 `/examples/Hic_Example.fa`；`/demo/result` 页面直接请求 `/data/test_groundtruth.json`、`/data/test_predict.json`。这些静态文件均不属于 `/api`，部署时随整个 `dist/` 一起上传。3D 示例为 1,048,576 bp，不符合首页 Quick Start 的长度上限。

## 8. 当前演示实现与新后端的分工

现有后端路由在 `../OINK-back/app/api/routes/jobs.py`，请求/响应模型在 `../OINK-back/app/schemas/`，任务占位与 5 秒演示状态在 `../OINK-back/app/services/jobs.py`，预计算 Track 和 Hi-C 文件的读取分别在 `../OINK-back/app/services/sequences.py` 与 `../OINK-back/app/services/hic.py`。

目前的 `pass` 不运行模型，5 秒完成状态也不代表推理成功。新后端需要在提交时保存 FASTA、选择项和 `job_id`，真正安排模型任务；任务完成后保存该 `job_id` 的结果，再让状态和结果接口返回实际数据。保留上述 HTTP 契约时，前端可先不改；如果修改字段或返回格式，应同步调整 `src/data/jobs.js`、`JobWaitingPage.vue`、`JobResultPage.vue` 和 `HiCHeatmap.vue`。
