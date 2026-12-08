# OINK-CODE 网页原型

这是从 `../DNA_model.html` 拆出的 Vue 页面项目。原文件保持不变。首页、Track、三维预测和示例结果分别使用独立的网址；首页与两个预测页共用原型风格的三标签界面，组织选择器与预测输入表单为共用组件。

与新后端对接时，先阅读 [前端 API 对接说明](API_HANDOFF.md)。

## 本地运行

需要 Node.js 20.19+ 或 22.12+。在本文件夹打开终端：

```powershell
npm install
npm run dev
```

按终端显示的网址打开浏览器，通常是 `http://127.0.0.1:5173/`。请通过开发服务器访问，不要双击 `index.html`。

这台机器普通终端当前检测到 Node.js 16.20.2，版本低于本项目要求。若暂时不切换系统 Node，依赖安装完成后也可以在 PowerShell 中使用 Codex 随附的 Node.js 24 启动开发服务器：

```powershell
& 'C:\Users\shime\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe' .\node_modules\vite\bin\vite.js --host 127.0.0.1
```

构建检查：

```powershell
npm run build
npm run preview
```

## Docker Compose 部署

项目根目录的 `compose.yaml` 将 `OINK/dist/` 挂载为 Nginx 的网页目录，并将 `OINK/nginx.conf` 挂载为 Nginx 配置。先在本地执行 `npm run build`，再把生成的整个 `dist/` 文件夹上传到服务器的 `/public/yxzhao/oink/OINK/dist/`，确保其中直接包含 `index.html`、`assets/` 和 `examples/Example.fa`。首次部署时在服务器的 `/public/yxzhao/oink/` 运行 `docker compose up -d`；此后覆盖 `dist/` 内的文件通常无需重启容器，浏览器刷新即可看到新版本。修改 `nginx.conf` 后，需要重载 Nginx 配置。默认使用服务器的 8303 端口访问网页，8304 端口直接访问 API（如 `/docs`）；网页中的 `/api` 请求仍由 Nginx 转发到 API。若端口已占用，可在同目录的 `.env` 文件中设置 `OINK_HTTP_PORT` 和 `OINK_API_PORT`。

首页示例下载文件的源文件是 `public/examples/Example.fa`（165,600 bp）。Vite 构建时会把它复制到 `dist/examples/Example.fa`，网页通过 `/examples/Example.fa` 下载；它不经过后端 API，也无需为现有 Nginx 单独配置路由。更换示例时，在本地替换源文件并重新执行 `npm run build`，再上传更新后的整个 `dist/`。部署后可访问 `http://服务器IP:8303/examples/Example.fa` 检查下载；若只上传了 `assets/` 而漏掉 `examples/`，下载会失败。

3D 页另有 `public/examples/Hic_Example.fa`（1,048,576 bp），构建后地址为 `/examples/Hic_Example.fa`。它符合 3D 页的精确长度要求，也可用于 Track 页；但超过首页 Quick Start 的 200,000 bp 上限，不能替换首页的 `Example.fa`。上传 `dist/` 时须包含这两个示例文件。

## 页面地址与调试

| 页面 | 地址 |
| --- | --- |
| 首页 | `/` |
| Track | `/predict/track` |
| 三维预测 | `/predict/3d` |
| 示例结果 | `/demo/result` |

建议在浏览器里依次点击首页入口、GO、返回首页，再测试浏览器后退/前进。随后直接输入上述三个子页面地址，并在每页刷新，确认路由仍能加载。默认示例结果页还应能读到 `/data/` 下的两份 JSON 并显示可拖动的图表。若失败，请打开浏览器开发者工具的 Console 和 Network 查看报错与数据请求状态。

当前采用 **History 路由**，网址没有 `#`。Vite 开发服务器和 `npm run preview` 会处理子页面刷新。正式部署时，网站服务器必须把未知页面路径回退到本项目的 `index.html`；否则直接打开 `/predict/track` 可能出现 404。若要把项目挂在网站的子目录，应同步调整 `vite.config.js` 的 `base` 和部署回退规则。仅能托管静态文件、无法设置回退规则时，可以把 `src/router.js` 的 `createWebHistory` 改成 `createWebHashHistory`，得到 `/#/predict/track` 形式的网址。

## 目前的功能边界

- Quick Start 输入框初始为空，可手动输入或上传 FASTA，也可下载示例文件后再上传；空输入不会提交。提交后进入任务等待页，当前后端仍使用预计算数据演示结果流程。
- Track 与三维页面可填写 FASTA、选择跨组织 Sample，并检查输入；模型 API 尚未接入，界面不会伪装成已完成预测。
- `public/images/` 包含原项目的两张展示图片。

后续接入模型时，建议由后端返回任务 ID，再用 `/results/:id` 展示任务状态和结果，避免只把大结果保存在浏览器内存中。
