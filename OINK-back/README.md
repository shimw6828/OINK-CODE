# OINK-CODE 后端

本目录是 OINK-CODE 的 FastAPI 服务，负责接收预测任务、查询任务状态和提供结果下载。当前版本使用预计算数据提供示例结果；真实模型的接入步骤见 [模型接入说明](MODEL_INTEGRATION.md)。

接口请求与响应格式见 [前端 API 对接说明](../OINK/API_HANDOFF.md)。服务启动后也可访问 `/docs` 查看自动生成的 API 文档。

## Docker Compose 部署

仓库根目录的 `compose.yaml` 将后端目录只读挂载到容器的 `/app/`。部署前按服务器实际路径调整挂载源目录。修改 `app/` 代码或 `example/` 数据后，在仓库根目录运行 `docker compose restart api` 使服务重新加载。

修改 Python 依赖或 Dockerfile 后，运行 `docker compose up -d --build api`。修改挂载或端口配置后，运行 `docker compose up -d api` 重建容器。完整部署步骤见 [Docker 部署说明](../DOCKER-DEPLOY.md)。

## 本地启动（PowerShell）

需要 Python 3.10 及以上。在本目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动后访问 [交互式 API 文档](http://127.0.0.1:8000/docs) 或 [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)。

## 前端连接与跨域

本地默认允许 `http://127.0.0.1:5173` 和 `http://localhost:5173` 的前端请求。使用其他前端地址时，在启动前设置允许来源，多个地址以英文逗号分隔：

```powershell
$env:OINK_CORS_ORIGINS = 'http://localhost:5173,http://localhost:3000'
```

前端开发服务器默认将 `/api` 代理到 `127.0.0.1:8000`。使用不同地址时，可通过前端的 `VITE_API_BASE_URL` 指定 API 基地址。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
