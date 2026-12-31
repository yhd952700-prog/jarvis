# 5 分钟跑起来

面向「我现在就想把贾维斯用起来」的人。Windows 口径，Git Bash / PowerShell 均可。

## 最短路径

**双击**仓库根目录的 `start-jarvis.bat` —— 完事。

**第一次启动会先弹一个黑窗口**（命令行向导）问管理员账号和登录密码；模型可以选「跳过」。
答完它才会继续启动；第二次起不再问。

命令行等价：

```bash
cd D:\Jarvis-AI-OS
.venv\Scripts\python.exe scripts\start_jarvis.py
```

浏览器会自动打开 `http://127.0.0.1:8080`。完成。

> 默认是**单端口模式**：网关根路径同源服务 ui2 工作台（`ui2-workbench/` 同步副本）。
> 若 `ui2-workbench/` 缺失，启动器会报 `[FAIL]` 并提示确认它随包齐全；没有旧前端回退。

## 分步（只起网关，工作台同端口）

```bash
cd D:\Jarvis-AI-OS
.venv\Scripts\python.exe -m uvicorn src.gateway.main:app --host 127.0.0.1 --port 8080
# 浏览器打开 http://127.0.0.1:8080 即 ui2 工作台
```

## 确认它真的活着

```bash
curl --noproxy '*' http://127.0.0.1:8080/v1/health
```

期望：`{"status":"ok","timestamp":...}`

> `curl` 后的 `--noproxy '*'` **不能省**。本机 env 里有代理，不加会把 localhost
> 也送去代理，报 `upstream connect failed`——那不是服务挂了。

## 试一次真实对话

```bash
curl --noproxy '*' -X POST http://127.0.0.1:8080/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"你好，用一句话介绍你自己","session_id":"smoke"}'
```

期望（约 5 秒，走本机 Ollama `qwen2.5:3b` 真实推理）：

```json
{"reply":"我是贾维斯，一个由十源DNA统一形成的AI操作系统人格…","status":"completed","turn":1,…}
```

## 跑一次端到端冒烟

```bash
.venv\Scripts\python.exe scripts\smoke_mvp.py
```

## 停止

在启动器终端按 `Ctrl+C`。启动器会把网关子进程一起关掉，不留孤儿进程。

## 常见故障

| 现象 | 原因与处理 |
| --- | --- |
| `upstream connect failed` | curl 走了代理，加 `--noproxy '*'` |
| 启动器报「未找到 node」 | Node.js 没装或不在 PATH |
| 启动器报 ui2 工作台缺失 | `ui2-workbench/` 不齐全：用完整仓库/安装包覆盖补齐，不要只复制可执行文件 |
| 网关起来了但对话很慢/失败 | Ollama 没起或没模型：`ollama pull qwen2.5:3b` |
| `docker compose up` 报 daemon | 本机 Docker daemon 没运行，**走上面的原生方式** |
| `/v1/policy/*` 返回 401 | 刻意设计，需要审批令牌：`scripts/issue_console_token.py --list` |
| 审批中心没有可签发的主体 | 未登记人类身份（C-7 正向白名单）：<br>`scripts/register_human_identity.py --principal <name>` |
