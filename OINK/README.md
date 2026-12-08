# OINK-CODE 前端

OINK-CODE 前端基于 Vue 和 Vite，提供 DNA 序列输入、Track 与 3D 预测任务提交、任务状态查询和结果展示。

与新后端对接时，先阅读 [前端 API 对接说明](API_HANDOFF.md)。

## 本地运行

需要 Node.js 20.19+ 或 22.12+。在本目录运行：

```powershell
npm ci
npm run dev
```

按终端显示的网址打开浏览器，通常是 `http://127.0.0.1:5173/`。生产构建及本地预览：

```powershell
npm run build
npm run preview
```

## 部署

仓库根目录的 `compose.yaml` 使用 Nginx 提供 `OINK/dist/` 中的静态文件，并将 `/api` 转发到 FastAPI。部署时上传完整的 `dist/`，其中应包含 `index.html`、`assets/`、`examples/`、`images/` 和 `data/`。也可以在服务器上执行 `npm ci && npm run build` 生成这些文件。

Compose 示例默认使用 8303 端口访问网页、8304 端口访问 API。按实际服务器位置调整 `compose.yaml` 中的后端挂载路径；如需更改端口，可在仓库根目录的 `.env` 中设置 `OINK_HTTP_PORT` 和 `OINK_API_PORT`。部署命令和环境要求见 [Docker 部署说明](../DOCKER-DEPLOY.md)。

`public/examples/` 中的 FASTA 文件会在构建时复制到 `dist/examples/`，由 Web 服务器直接提供下载。更新示例文件后需要重新构建并提交 `dist/`。

| 页面 | 示例文件 | 序列长度 |
| --- | --- | ---: |
| 首页 Quick Start | `Example.fa` | 165,600 bp |
| 3D 预测 | `Hic_Example.fa` | 1,048,576 bp |

## 页面地址

| 页面 | 地址 |
| --- | --- |
| 首页 | `/` |
| Track | `/predict/track` |
| 三维预测 | `/predict/3d` |
| 示例结果 | `/demo/result` |

前端使用 History 路由。生产环境需要将未匹配的页面路径回退到 `index.html`，以支持直接打开或刷新子页面；仓库中的 `nginx.conf` 已配置此规则。API 请求默认发送到同源 `/api`。接口约定和可选的 `VITE_API_BASE_URL` 配置见 [前端 API 对接说明](API_HANDOFF.md)。
