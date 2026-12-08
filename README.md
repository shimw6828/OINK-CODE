# OINK-CODE

OINK-CODE 的前后端项目：Vue/Vite 前端、FastAPI 后端，以及 Docker Compose 部署配置。

| 目录或文件 | 用途 |
| --- | --- |
| `OINK/` | 前端源码、静态示例文件、Nginx 配置；参见 [前端说明](OINK/README.md) 和 [API 对接说明](OINK/API_HANDOFF.md) |
| `OINK-back/` | FastAPI 接口、示例数据与测试；参见 [后端说明](OINK-back/README.md) 和 [模型接入说明](OINK-back/MODEL_INTEGRATION.md) |
| `compose.yaml` | 现有 Docker Compose 部署配置 |
| `DOCKER-DEPLOY.md` | 部署步骤 |

前端的 `dist/` 纳入版本管理，便于直接获取构建产物；修改前端源码后，先在 `OINK/` 运行 `npm install` 和 `npm run build`，再提交更新后的 `dist/`。`node_modules/` 和后端虚拟环境不纳入版本管理。后端依赖见 `OINK-back/pyproject.toml`。当前后端使用仓库中的预计算示例数据演示任务流程，真实模型任务的接入位置见模型接入说明。
