# OINK Docker 部署步骤

本配置只构建 `OINK`（v1）和 `OINK-back`。`v2` 不参与部署。

## 1. 从 Windows 上传

已在本目录生成 `oink-deploy.tar.gz`，内含 `compose.yaml`、`OINK/` 和 `OINK-back/`。在 Windows PowerShell 中执行，把 `USER`、`SERVER_IP` 和 SSH 端口改成实际值：

```powershell
cd 'E:\work\DNA大模型\DNA_html'
scp -P 22 .\oink-deploy.tar.gz USER@SERVER_IP:~/
ssh -p 22 USER@SERVER_IP
```

如需重新生成部署包，可在本目录执行：

```powershell
tar.exe -czf oink-deploy.tar.gz --exclude=OINK/node_modules --exclude=OINK/dist --exclude=OINK/.npm-cache --exclude=OINK/.git --exclude=OINK/.env --exclude=OINK-back/.venv --exclude=OINK-back/.pytest_cache --exclude=OINK-back/.git --exclude=OINK-back/.env --exclude=OINK-back/tests --exclude=__pycache__ --exclude='*.egg-info' compose.yaml OINK OINK-back
```

## 2. 在 Linux 服务器解包并启动

登录后执行：

```sh
mkdir -p ~/oink
tar -xzf ~/oink-deploy.tar.gz -C ~/oink
cd ~/oink
docker compose version
docker compose config
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8080/api/health
```

如果当前用户运行 `docker` 提示没有权限，可在上述 Docker 命令前加 `sudo`。构建需要服务器能够拉取 Node、Nginx 和 Python 基础镜像，并下载 npm/pip 依赖。

默认监听服务器的 `0.0.0.0:8080`，浏览器使用 `http://服务器IP:8080/` 访问。Vue 的 history 路由回退和 `/api` 代理已由容器内 Nginx 处理，因此前后端共用一个端口。请在服务器防火墙或云平台安全组开放实际使用的 TCP 端口。

如果服务器上的旧 `my-naginx` 容器仍在运行，可让它继续使用原来的 8210/8212 端口；本项目的 `web` 容器使用独立的 8080 端口，不覆盖旧容器或旧 `default.conf`。旧配置中的 `/download` 和鸡、牛、猪图片卷属于旧网站，本项目不需要复制这些挂载。旧的 `proxy_pass http://.../;` 会去掉匹配到的 `/api/` 前缀，而本项目 FastAPI 路径本身以 `/api` 开头；本项目的 `nginx.conf` 使用不带末尾斜杠的 `proxy_pass http://api:8000;`，保留完整路径。

若 8080 已占用，可在启动前设置 `OINK_HTTP_PORT`，例如 `OINK_HTTP_PORT=8081 docker compose up -d --build`。若后续添加 HTTPS 反向代理，可把 `OINK_BIND_ADDRESS` 设为 `127.0.0.1`，让网站容器只在服务器本机监听。

## 3. 开放端口并验证

从另一台电脑打开 `http://服务器IP:8080/`、`/predict/track` 和 `/predict/3d`；直接刷新两个子页面，确认没有 404。提交一条有效 FASTA，验证等待页、结果页、Track CSV 下载与 Hi-C NPZ 下载。检查 API 和网页容器日志：

```sh
docker compose logs --tail=100 web api
```

若服务器本机的健康检查成功，但其他电脑无法打开网页，请检查服务器防火墙与云平台安全组是否允许 TCP 8080。若 8080 已被占用，在 `~/oink/.env` 中写入 `OINK_HTTP_PORT=8081` 等未占用端口，再执行 `docker compose up -d --build`，并开放该端口。

## 当前限制

后端任务保存在单个进程的内存中，因此 API 固定使用一个 worker。容器重启后，未完成任务的编号无法继续查询；当前返回的是预计算示例结果，尚未运行真实模型。后续接入耗时推理时，应使用持久化任务存储和 worker，再考虑扩容。

示例 `.npy` 和对应 JSON 打包在 API 镜像中。更新这些文件后需要重新构建镜像。接入大型模型或频繁更新数据时，可改用只读卷挂载并设置 `OINK_TRACK_FILE`、`OINK_HIC_FILE`。
