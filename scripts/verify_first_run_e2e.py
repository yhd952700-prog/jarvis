#!/usr/bin/env python3
"""首次安装端到端自检：模拟“刚装好的机器”，只用界面/公开 HTTP 接口完成闭环。

一条命令重跑（真实 Key 从参数或环境变量取，不写进仓库）::

    python scripts/verify_first_run_e2e.py --api-key sk-...
    JARVIS_E2E_API_KEY=sk-... python scripts/verify_first_run_e2e.py

覆盖的步骤（与用户的实际顺序一致）：

1. 全新空数据目录 + 不预置任何模型配置启动服务；
2. 记录控制台首页是否可打开、构建产物里是否有“去配置模型”的指引；
3. 无账号直达：回环 ``POST /v1/auth/local-session`` 静默换主人令牌
   （Hughes 2026-12-15 单人契约；旧密码登录路由已删，顺带断言其 404）；
4. 通过 ``POST /api/v2/model-hub/catalog`` 填 Key（选 deepseek 预设）并保存
   （新建未测不能直接设默认，与界面同序）；
5. ``POST /api/v2/model-hub/catalog/{id}/test`` 真实测试连接，测过后
   ``POST /api/v2/model-hub/catalog/{id}/default`` 设为默认；
6. ``POST /v1/chat`` 立刻发起真实对话（不重启）；
7. 杀掉进程、用同一数据目录重启，再对话一次（证明 Key 仍在、无需重填）；
8. 用错误 Key 测试连接，确认提示能说清是“Key 无效”而不是笼统失败。

被吊销 / 额度耗尽的 Key 结构性无法在 CI 凭空取得（没有真实被吊销的 Key、
也不能真把账户额度耗尽），这两类不属本脚本的 E2E 判定面：归类逻辑由
``tests/test_gateway_models_api.py`` 的归类单测覆盖（402→额度耗尽，
401+revoked/deactivated→已吊销）。本脚本会把这两项单列为
``[UNIT-COVERED]`` 如实打印“未用真实 Key 验证、由单测覆盖”，
**不**宣称它们 E2E 实测通过，也不计入 E2E 未验证——否则首装判定
永远失败、真回归反而被永久红淹没。

全程不手工改配置、不手工写数据库；数据目录由脚本用环境变量指向临时目录，
测试结束后删除（``--keep`` 可保留以便排查）。

退出码：0 = 全部 E2E 检查通过（单测覆盖项另行列明，不冒充 E2E 实测）；
1 = 有真实失败；3 = 未完全验证（NOT VERIFIED）。
真属 E2E 面、却在本环境无法取得证据的检查（例如缺 console/dist）
仍逐项打印哪几项没拿到证据、为什么，并以 3 退出，**永远不会**宣称 PASS。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))



class Checks:
    def __init__(self) -> None:
        self.failures: list[str] = []
        #: (name, reason) for E2E checks that could not obtain evidence
        #: here. Kept as pairs so the final NOT VERIFIED report can say
        #: *why*, not just count them. Any entry here means exit 3.
        self.skips: list[tuple[str, str]] = []
        #: (name, reason) for items structurally outside the E2E surface
        #: (a real revoked / quota-exhausted key cannot be obtained in
        #: CI) whose classification logic is covered by unit tests.
        #: Listed honestly in the report, never claimed as E2E-verified,
        #: and not counted as E2E NOT VERIFIED.
        self.unit_covered: list[tuple[str, str]] = []

    def ok(self, name: str, detail: str, elapsed_ms: Optional[float] = None) -> None:
        suffix = f"  ({elapsed_ms:.0f} ms)" if elapsed_ms is not None else ""
        print(f"  [PASS] {name}{suffix}\n         {detail}")

    def fail(self, name: str, detail: str) -> None:
        self.failures.append(name)
        print(f"  [FAIL] {name}\n         {detail}")

    def skip(self, name: str, detail: str) -> None:
        self.skips.append((name, detail))
        print(f"  [SKIP] {name}\n         {detail}")

    def unit_covered_item(self, name: str, detail: str) -> None:
        self.unit_covered.append((name, detail))
        print(f"  [UNIT-COVERED] {name}\n         {detail}")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _request(
    base: str,
    path: str,
    method: str = "GET",
    body: Optional[Dict[str, Any]] = None,
    token: Optional[str] = None,
    timeout: float = 40.0,
    headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(base + path, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            try:
                return response.status, json.loads(raw or b"{}")
            except json.JSONDecodeError:
                return response.status, raw.decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return exc.code, raw.decode("utf-8", "replace")


def _fresh_env(data_dir: Path, port: int) -> Dict[str, str]:
    """把所有持久化状态指到临时目录——等价于一台刚装好、还没有任何数据的机器。"""
    env = dict(os.environ)
    env.update(
        {
            "APP_ENV": "development",
            "HOST": "127.0.0.1",
            "PORT": str(port),
            "LOG_LEVEL": "warning",
            "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
            "JARVIS_HUMAN_IDENTITIES_FILE": str(data_dir / "human_identities.json"),
            "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": secrets.token_hex(32),
            "JARVIS_AUTH_SECRETS_FILE": str(data_dir / "auth_secrets.json"),
            "JARVIS_MODEL_CONFIG_DB": str(data_dir / "model_registry.sqlite3"),
            "JARVIS_MODEL_CONFIG_KEY_FILE": str(data_dir / "model_key.bin"),
            "CONVERSATION_DB_PATH": str(data_dir / "conversation_store.sqlite3"),
            "PERSONAL_CONTEXT_DB_PATH": str(data_dir / "personal_context.sqlite3"),
            "JARVIS_KNOWLEDGE_DB": str(data_dir / "knowledge.sqlite3"),
            "AUDIT_DB_PATH": str(data_dir / "audit.sqlite3"),
            "JARVIS_JWT_REVOCATION_DB": str(data_dir / "revocations.sqlite3"),
        }
    )
    return env


def _parse_actual_port(log_text: str, requested_port: int) -> int:
    """网关实际监听端口（日志实证），无信息时回退请求端口。

    重启时旧端口常未释放（TIME_WAIT / 子进程持握），网关自动顺延
    （CI 50895201617：53133 被占改用 53134）并打印
    ``[port] 端口 X 被占用，已自动改用 Y`` 与启动行
    ``贾维斯网关启动： http://127.0.0.1:Y``。轮询必须打实际端口，
    打请求端口只会等满超时（或误连旧进程残留应答）。
    """
    actual = requested_port
    for match in re.finditer(r"已自动改用\s*(\d+)", log_text):
        actual = int(match.group(1))
    for match in re.finditer(r"贾维斯网关启动：\s*http://[^:/\s]+:(\d+)", log_text):
        actual = int(match.group(1))
    return actual


class Gateway:
    def __init__(self, env: Dict[str, str], log_path: Path) -> None:
        self._env = env
        self._log_path = log_path
        self._proc: Optional[subprocess.Popen] = None
        self._log = None

    def _actual_base(self, requested_base: str) -> str:
        requested_port = int(requested_base.rsplit(":", 1)[1])
        try:
            log_text = self._log_path.read_text(
                encoding="utf-8", errors="replace")
        except OSError:
            log_text = ""
        actual = _parse_actual_port(log_text, requested_port)
        return f"http://127.0.0.1:{actual}"

    def start(self, base: str, checks: Checks) -> Optional[str]:
        """启动并等健康；返回实际 base（端口顺延时与请求不同），失败 None。"""
        self._log = open(self._log_path, "ab")
        self._proc = subprocess.Popen(
            [sys.executable, "-m", "src.gateway"],
            cwd=str(REPO_ROOT),
            env=self._env,
            stdout=self._log,
            stderr=subprocess.STDOUT,
        )
        deadline = time.monotonic() + 60.0
        while time.monotonic() < deadline:
            if self._proc.poll() is not None:
                checks.fail(
                    "服务启动",
                    f"进程提前退出（exit={self._proc.returncode}），日志：{self._tail()}",
                )
                return None
            actual_base = self._actual_base(base)
            try:
                status, _ = _request(actual_base, "/v1/health", timeout=3.0)
                if status == 200:
                    detail = actual_base
                    if actual_base != base:
                        detail += f"（请求端口被占，网关自动顺延，请求 {base}）"
                    checks.ok("服务启动并健康", detail)
                    return actual_base
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            time.sleep(0.4)
        checks.fail("服务启动", f"60s 内 /v1/health 未就绪，日志：{self._tail()}")
        return None

    def stop(self, base: Optional[str] = None) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=10)
        if self._log is not None:
            self._log.close()
            self._log = None
        if base:
            # 确认旧进程真退出、旧端点不再应答，再允许重启轮询——
            # 否则重启健康检查可能误连旧进程残留，把「重启后」测成假的。
            # 端口本身未释放（TIME_WAIT）不阻塞：新进程顺延后由
            # _parse_actual_port 解析实际端口轮询。
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline:
                try:
                    _request(base, "/v1/health", timeout=1.0)
                except (urllib.error.URLError, TimeoutError, ConnectionError):
                    return
                time.sleep(0.3)
            print(f"  [警告] 旧端点 {base} 在进程退出后仍应答，"
                  "重启将按日志实际端口轮询")

    def _tail(self, lines: int = 12) -> str:
        try:
            text = self._log_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return "<无日志>"
        return "\n".join(text.splitlines()[-lines:]) or "<无日志>"


def _find_console_asset(html: str) -> Optional[str]:
    marker = "<script"
    for chunk in html.split(marker)[1:]:
        if 'src="' not in chunk:
            continue
        src = chunk.split('src="', 1)[1].split('"', 1)[0]
        if src.endswith(".js"):
            return src
    return None


def _console_guidance(base: str, checks: Checks) -> None:
    status, html = _request(base, "/", timeout=10.0)
    # 根入口恒为 ui2 工作台外壳（标题标记），旧 console 为 React root 标记；
    # 两者任一在位才算首页真返回，纯 200（如 API JSON）不算。
    shell = isinstance(html, str) and (
        "JARVIS 贾维斯工作台" in html or "<div id=\"root\"" in html
    )
    if status != 200 or not shell:
        checks.fail("控制台可打开", f"GET / -> HTTP {status}，未返回工作台首页")
        return
    checks.ok("控制台可打开", "GET / -> 200, 返回工作台 index.html")

    # ui2 外壳文案内联在 index.html 本身；旧 console 文案在 JS 资产里。
    # 先查外壳，查不到再取第一个 JS 资产，两处都没有才判失败。
    hints = [
        text
        for text in ("去配置模型", "添加模型", "连接模型", "API Key")
        if text in html
    ]
    if not hints:
        asset = _find_console_asset(html)
        if asset:
            asset_status, script = _request(base, asset, timeout=15.0)
            if asset_status == 200 and isinstance(script, str):
                hints = [
                    text
                    for text in ("去配置模型", "添加模型", "连接模型", "API Key")
                    if text in script
                ]
    if hints:
        checks.ok("控制台有“去填 Key”指引", f"构建产物包含：{'、'.join(hints)}")
    else:
        checks.fail(
            "控制台有“去填 Key”指引",
            "构建产物里没有找到“去配置模型/添加模型/连接模型/API Key”文案；"
            "用户会看到一个不知道怎么开始的界面",
        )


def _local_session(base: str, checks: Checks) -> Optional[str]:
    """单人契约入口：回环 local-session 静默换主人令牌，无注册/登录墙。

    旧 ``POST /v1/auth/login`` 已随 legacy12 删除（CI 50874825980 登录
    404 即脚本未跟）；这里顺带断言删除面仍是 404，复活密码登录即红。
    """
    status, _ = _request(
        base, "/v1/auth/login", "POST",
        {"principal": "owner", "secret": "not-a-real-password"},
    )
    if status == 404:
        checks.ok("无密码登录面（已删除路由保持 404）", "POST /v1/auth/login -> 404")
    else:
        checks.fail("无密码登录面（已删除路由保持 404）", f"POST /v1/auth/login -> HTTP {status}")
    started = time.monotonic()
    status, payload = _request(
        base, "/v1/auth/local-session", "POST", {"client": "web"},
        headers={"Origin": base},
    )
    elapsed = (time.monotonic() - started) * 1000
    if (status == 200 and isinstance(payload, dict)
            and payload.get("access_token")
            and payload.get("auth_method") == "local"):
        checks.ok(
            "本机会话直达（local-session）",
            f"principal={payload.get('principal')} auth_method=local "
            f"needs_model_setup={payload.get('needs_model_setup')}",
            elapsed,
        )
        return str(payload["access_token"])
    checks.fail(
        "本机会话直达（local-session）",
        f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}",
    )
    return None


def _add_model(
    base: str,
    token: str,
    preset: Dict[str, Any],
    api_key: str,
    model_override: Optional[str],
    checks: Checks,
) -> Optional[str]:
    body = {
        "name": "DeepSeek（首次自检）",
        "provider": preset.get("provider") or "deepseek",
        "base_url": preset.get("base_url") or "https://api.deepseek.com",
        "model": model_override or preset.get("model") or "deepseek-chat",
        "api_key": api_key,
        "timeout": 30,
        # 现行契约：新建模型未测试通过不能直接设默认（409）。与用户实际
        # 顺序一致——先保存，测试连接通过后再设为默认（见 _set_default）。
        "is_default": False,
    }
    started = time.monotonic()
    status, payload = _request(base, "/api/v2/model-hub/catalog", "POST", body, token)
    elapsed = (time.monotonic() - started) * 1000
    if status not in (200, 201) or not isinstance(payload, dict):
        checks.fail("填写 Key 并保存", f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}")
        return None
    model_id = str(payload.get("id") or payload.get("model_id") or "")
    serialized = json.dumps(payload, ensure_ascii=False)
    if api_key in serialized:
        checks.fail("填写 Key 并保存", "响应里出现了明文 API Key")
    elif not model_id:
        checks.fail("填写 Key 并保存", f"响应没有模型 id：{serialized[:300]}")
    else:
        checks.ok("填写 Key 并保存（无需重启）", f"model_id={model_id} provider={body['provider']}", elapsed)
    return model_id or None


def _probe_saved(base: str, token: str, model_id: str, checks: Checks) -> bool:
    started = time.monotonic()
    status, payload = _request(base, f"/api/v2/model-hub/catalog/{model_id}/test", "POST", None, token)
    elapsed = (time.monotonic() - started) * 1000
    ok = status == 200 and isinstance(payload, dict) and payload.get("ok") is True
    if ok:
        checks.ok(
            "真实测试连接",
            f"provider={payload.get('provider')} model={payload.get('model')} "
            f"上游延迟={payload.get('latency_ms')} ms",
            elapsed,
        )
    else:
        checks.fail(
            "真实测试连接",
            f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}",
        )
    return ok


def _set_default(base: str, token: str, model_id: str, checks: Checks) -> bool:
    """测试通过后设为默认——与界面「保存 → 测试连接 → 设为默认」同序。"""
    started = time.monotonic()
    status, payload = _request(
        base, f"/api/v2/model-hub/catalog/{model_id}/default", "POST", None, token
    )
    elapsed = (time.monotonic() - started) * 1000
    ok = status == 200 and isinstance(payload, dict)
    if ok:
        checks.ok("测试通过后设为默认", f"model_id={model_id}", elapsed)
    else:
        checks.fail(
            "测试通过后设为默认",
            f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}",
        )
    return ok


def _chat(base: str, token: str, session: str, checks: Checks, label: str) -> Optional[str]:
    started = time.monotonic()
    status, payload = _request(
        base,
        "/v1/chat",
        "POST",
        {"message": "请用一句话回答：1+1 等于几？", "session_id": session},
        token,
        timeout=60.0,
    )
    elapsed = (time.monotonic() - started) * 1000
    if status != 200 or not isinstance(payload, dict):
        checks.fail(label, f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}")
        return None
    reply = str(payload.get("reply") or "").strip()
    knowledge = payload.get("knowledge") if isinstance(payload.get("knowledge"), dict) else {}
    if not reply:
        checks.fail(label, f"回复为空：{json.dumps(payload, ensure_ascii=False)[:300]}")
        return None
    checks.ok(
        label,
        f"reply={reply[:60]!r} 端到端={elapsed:.0f} ms "
        f"knowledge.used={knowledge.get('used')} reason={knowledge.get('reason')}",
        elapsed,
    )
    return reply


def _wrong_key_probe(
    base: str, token: str, preset: Dict[str, Any], checks: Checks
) -> None:
    body = {
        "provider": preset.get("provider") or "deepseek",
        "base_url": preset.get("base_url") or "https://api.deepseek.com",
        "model": preset.get("model") or "deepseek-chat",
        "api_key": "sk-definitely-not-a-real-key-000000",
        "timeout": 20,
    }
    started = time.monotonic()
    status, payload = _request(base, "/api/v2/model-hub/catalog/test", "POST", body, token)
    elapsed = (time.monotonic() - started) * 1000
    if status != 200 or not isinstance(payload, dict):
        checks.fail("错误 Key 的提示", f"HTTP {status}: {json.dumps(payload, ensure_ascii=False)[:300]}")
        return
    if payload.get("ok") is True:
        checks.fail("错误 Key 的提示", "错误 Key 竟然测试成功了")
        return
    reason = payload.get("reason")
    detail = str(payload.get("detail") or "")
    if reason == "invalid_key" and "无效" in detail:
        checks.ok("错误 Key 的提示能说清类别", f"reason={reason} detail={detail[:80]!r}", elapsed)
    else:
        checks.fail(
            "错误 Key 的提示能说清类别",
            f"reason={reason!r} detail={detail[:120]!r}（期望 invalid_key + 中文提示）",
        )


def _plain_key_absent(data_dir: Path, api_key: str, checks: Checks) -> None:
    db_path = data_dir / "model_registry.sqlite3"
    try:
        blob = db_path.read_bytes()
    except OSError as exc:
        checks.fail("Key 加密落库", f"读不到 {db_path}: {exc}")
        return
    if api_key.encode("utf-8") in blob:
        checks.fail("Key 加密落库", "数据库文件里出现了明文 Key")
    else:
        checks.ok("Key 加密落库", "SQLite 文件中不含明文 Key（仅读取校验，未写入）")


def _report(checks: Checks) -> int:
    """Final verdict: 0 = E2E PASS, 1 = FAIL, 3 = NOT VERIFIED.

    Unit-covered items (revoked / quota-exhausted key classification)
    are outside the E2E surface: they are listed as covered by unit
    tests, never claimed as E2E-verified, and do not turn an otherwise
    fully-evidenced E2E run into NOT VERIFIED. A genuine E2E skip
    still exits 3; a genuine failure still exits 1.
    """
    print("\n" + "=" * 60)
    if checks.unit_covered:
        print(
            f"  单测覆盖项（{len(checks.unit_covered)} 项，未在本脚本用真实 Key "
            "验证，不宣称 E2E 实测通过）："
        )
        for name, reason in checks.unit_covered:
            print(f"  - {name}: {reason}")
    if checks.failures:
        print(f"结果：FAIL（{len(checks.failures)} 项失败，{len(checks.skips)} 项未验证）")
        for name in checks.failures:
            print(f"  - {name}")
        return 1
    if checks.skips:
        # A skip is NOT a pass. This script can never claim PASS while some
        # E2E check could not obtain real evidence in this environment --
        # exit 3 makes that visible to CI instead of hiding it behind a
        # green tick.
        print(
            f"结果：NOT VERIFIED（未完全验证：{len(checks.skips)} 项无法在本环境取得证据）"
        )
        print("  未完全验证的项目（不宣称 PASS）：")
        for name, reason in checks.skips:
            print(f"  - {name}: {reason}")
        return 3
    print(
        "结果：PASS（E2E 检查 0 项失败，0 项未验证"
        + (
            f"；另 {len(checks.unit_covered)} 项由单测覆盖，见上）"
            if checks.unit_covered
            else "）"
        )
    )
    return 0


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--api-key", default=os.environ.get("JARVIS_E2E_API_KEY", ""),
        help="真实提供方 API Key（也可用环境变量 JARVIS_E2E_API_KEY）",
    )
    parser.add_argument("--model", default="", help="覆盖预设模型名")
    parser.add_argument("--keep", action="store_true", help="保留临时数据目录用于排查")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.api_key.strip():
        print("需要 --api-key 或 JARVIS_E2E_API_KEY", file=sys.stderr)
        return 2

    checks = Checks()
    data_dir = Path(tempfile.mkdtemp(prefix="jarvis-first-run-"))
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    print(f"临时数据目录: {data_dir}\n服务地址: {base}\n")

    gateway: Optional[Gateway] = None
    try:
        print("[1] 全新空数据目录 + 不预置模型配置启动")
        env = _fresh_env(data_dir, port)
        gateway = Gateway(env, data_dir / "gateway.log")
        base = gateway.start(base, checks)
        if not base:
            return 1

        print("\n[2] 控制台首屏与指引")
        _console_guidance(base, checks)
        status, health = _request(base, "/v1/health")
        print(f"  /v1/health -> HTTP {status}: {json.dumps(health, ensure_ascii=False)[:220]}")

        print("\n[3] 本机会话直达并确认“还没有任何模型”")
        token = _local_session(base, checks)
        if not token:
            return 1
        status, models = _request(base, "/api/v2/model-hub/catalog", token=token)
        count = len(models.get("models") or []) if isinstance(models, dict) else -1
        if status == 200 and count == 0:
            checks.ok("空模型状态可查询", "GET /api/v2/model-hub/catalog -> 0 个模型（未预置）")
        else:
            checks.fail("空模型状态可查询", f"HTTP {status}, models={count}")

        status, presets = _request(base, "/api/v2/model-hub/presets", token=token)
        preset = {}
        if status == 200 and isinstance(presets, dict):
            preset = next(
                (item for item in presets.get("presets") or [] if item.get("provider") == "deepseek"),
                {},
            )
        if not preset:
            checks.fail("提供方预设可用", f"HTTP {status}: 未找到 deepseek 预设")
            preset = {"provider": "deepseek", "base_url": "https://api.deepseek.com", "model": "deepseek-chat"}

        print("\n[4] 填 Key → 保存（不重启）")
        model_id = _add_model(base, token, preset, args.api_key.strip(), args.model, checks)
        if not model_id:
            return 1

        print("\n[5] 立刻测试连接，测过再设为默认")
        if _probe_saved(base, token, model_id, checks):
            _set_default(base, token, model_id, checks)

        print("\n[6] 不重启，立刻发起真实对话")
        _chat(base, token, "first-run-session", checks, "真实对话（首次安装）")
        _plain_key_absent(data_dir, args.api_key.strip(), checks)

        print("\n[7] 重启后 Key 仍在、无需重填")
        gateway.stop(base)
        gateway = Gateway(env, data_dir / "gateway-restart.log")
        base = gateway.start(base, checks)
        if not base:
            return 1
        token2 = _local_session(base, checks)
        if not token2:
            return 1
        status, models2 = _request(base, "/api/v2/model-hub/catalog", token=token2)
        kept = (
            status == 200
            and isinstance(models2, dict)
            and len(models2.get("models") or []) >= 1
        )
        (checks.ok if kept else checks.fail)(
            "重启后模型配置仍在",
            "GET /api/v2/model-hub/catalog -> 1 个模型" if kept else f"HTTP {status}: {json.dumps(models2, ensure_ascii=False)[:200]}",
        )
        _chat(base, token2, "first-run-session-after-restart", checks, "真实对话（重启后）")

        print("\n[8] 错误 Key 的提示")
        _wrong_key_probe(base, token2, preset, checks)
        checks.unit_covered_item(
            "被吊销的 Key",
            "结构性无法在 CI 取得真实被吊销的 Key，未用真实 Key 验证；"
            "归类逻辑（401+revoked/deactivated -> key_revoked）"
            "由 tests/test_gateway_models_api.py 单测覆盖",
        )
        checks.unit_covered_item(
            "额度耗尽的 Key",
            "结构性无法在 CI 耗尽真实账户额度，未用真实 Key 验证；"
            "归类逻辑（402 / insufficient balance -> quota_exhausted）"
            "由 tests/test_gateway_models_api.py 单测覆盖",
        )
    finally:
        if gateway is not None:
            gateway.stop(base)
        if args.keep:
            print(f"\n保留数据目录: {data_dir}")
        else:
            import shutil

            shutil.rmtree(data_dir, ignore_errors=True)

    return _report(checks)


if __name__ == "__main__":
    raise SystemExit(main())
