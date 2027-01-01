"""Langflow 整套官方用法真跑 POC（Actions 重活，本机不跑）。

官方用法：pip install langflow==1.14.1（哈希锁
packaging/ci-langflow-poc-requirements.txt）→
LANGFLOW_SUPERUSER_PASSWORD 设超管 → `langflow run
--host 127.0.0.1 --port 7860 --no-open-browser` →
GET /health_check、GET /api/v1/version、
POST /api/v1/login 拿 token（证明整套服务+鉴权真起）。
流运行 /api/v1/run/{flow_id} 须先建流+API key，属接线面，
权威裁定前不在 POC 内冒充。

Actions 预检 15 项（重活上 runner 前逐项核）：
1 代码已推恢复分支 workflow 在仓触发对 2 runner ubuntu-24.04
3 Actions 权限/额度 4 旧 run concurrency 取消
5 依赖哈希锁齐（464 包）6 Python 3.12 钉死
7 Node 不需要 8 镜像 digest 不适用（pip 哈希锁代）
9 secrets 不需要（超管密码 POC 内生成不落盘）
10 服务容器不需要（进程内起停）11 collection 零报错
12 引用文件存在（本脚本+锁+状态出口+测试）
13 fixture 不需要 14 超时算术：tools job 20min，
安装+启动轮询上限 600s 内 15 JUnit/日志归档定位
（step 日志即证据，失败 tail 服务日志）。
"""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:7860"


def _get(path: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(BASE + path, timeout=10) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001 - POC reports honestly
        return 0, str(exc)


def main() -> int:
    password = secrets.token_urlsafe(24)
    env = dict(os.environ)
    env["LANGFLOW_SUPERUSER"] = "langflow"
    env["LANGFLOW_SUPERUSER_PASSWORD"] = password
    env["LANGFLOW_AUTO_LOGIN"] = "false"
    env["DO_NOT_TRACK"] = "true"
    proc = subprocess.Popen(
        [sys.executable, "-m", "langflow", "run",
         "--host", "127.0.0.1", "--port", "7860",
         "--no-open-browser"],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True)
    try:
        deadline = time.time() + 600
        health = ""
        while time.time() < deadline:
            if proc.poll() is not None:
                print("langflow exited early rc=", proc.returncode)
                print((proc.stdout.read() or "")[-4000:])
                return 1
            code, body = _get("/health_check")
            if code == 200:
                health = body
                break
            time.sleep(5)
        if not health:
            print("health_check timeout")
            return 1
        print("health_check:", health[:200])
        code, body = _get("/api/v1/version")
        print("version:", code, body[:200])
        if code != 200 or "1.14.1" not in body:
            print("version mismatch, expected 1.14.1")
            return 1
        data = urllib.parse.urlencode(
            {"username": "langflow", "password": password}).encode()
        req = urllib.request.Request(
            BASE + "/api/v1/login", data=data,
            headers={"Content-Type":
                     "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req, timeout=30) as r:
            token = json.loads(r.read())["access_token"]
        print("login ok, token len", len(token))
        print("LANGFLOW POC PASS")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
