"""备份 / 迁移端到端验收（真实网关进程 + 真实临时数据目录）。

现行契约（legacy12 单人主人，database-82e01f067e4a 重瞄）：无注册/
密码登录面，主人经回环 ``POST /v1/auth/local-session`` 直达
（principal=owner 且为 root 节点）；旧账号树造数（root1/member1
注册/激活/登录）已删，删除面在本脚本内以 404 负测钉住，不复活。

覆盖：

1. 造一份有内容的主人数据（两名员工、两目标、三记忆、两会话、
   两知识文档、两条模型配置），导出加密包 → 在**全新数据目录**
   导入 → 逐项核对。
2. 权限边界：``scope=self`` 与 ``scope=all`` 两包都只含主人本人；
   模型 Key 按现行契约**不随包**（无明文、无 api_key_enc、无
   口令保险箱、回执 member_keys_included=False），导入后配置行
   保留但 Key 状态 missing，须在新机重填。
3. 加密：错误口令、篡改一个字节、损坏包都必须被拒。
4. 换机：整目录拷到新路径，按安装器 ``data-dir.txt`` marker 解析后启动，
   主人 local-session 直达、记忆/知识库/员工/目标可读。
5. 失败路径：导入到已有数据的实例、导入损坏包、导入时磁盘满（SQLite 层注入
   ``database or disk is full``）。

运行：
    .venv\\Scripts\\python.exe scripts/acceptance/backup_migration_e2e.py
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[2]
# Windows venv layout when present (installed tree); otherwise the
# interpreter running this script (Linux Actions backup-restore-e2e
# runs the same drill with the locked venv on PATH).
_VENV_PY = REPO / ".venv" / "Scripts" / "python.exe"
PY = _VENV_PY if _VENV_PY.exists() else Path(sys.executable)
sys.path.insert(0, str(REPO))

from src.common.sqlite_connection import connect_sqlite_readonly  # noqa: E402

PASSPHRASE = "migration-passphrase-123"
WRONG = "wrong-passphrase-456"
ROOT_KEY = "sk-root-migration-0001"
MEMBER_KEY = "sk-member-migration-0002"

OWNER = "owner"
ROOT_DOC = "主人知识库甲：贾维斯备份迁移验证，包含唯一的检索锚点 ALPHA-ROOT-9527。"
MEMBER_DOC = "主人知识库乙：换机迁移验证，包含唯一的检索锚点 BETA-MEMBER-8642。"


# --------------------------------------------------------------------------- #
# HTTP / 进程基础设施
# --------------------------------------------------------------------------- #

def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def request(
    method: str, url: str, payload: Any = None, token: str = "",
    timeout: float = 120.0, headers: Optional[Dict[str, str]] = None,
) -> Tuple[int, Any]:
    data = None
    headers = {"Accept": "application/json", **(headers or {})}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except ValueError:
            body = {"raw": raw}
        return exc.code, body
    except Exception as exc:  # noqa: BLE001
        return 0, {"error": f"{type(exc).__name__}: {exc}"}


def data_path_env(data_dir: Path) -> Dict[str, str]:
    """与 ``scripts/launch_installed.data_path_env`` 保持同构。"""
    return {
        "JARVIS_DATA_DIR": str(data_dir),
        "JARVIS_WORKSPACE_ROOT": str(data_dir / "workspace"),
        "JARVIS_HUMAN_IDENTITIES_FILE": str(data_dir / "config" / "human_identities.json"),
        "JARVIS_AUTH_SECRETS_FILE": str(data_dir / "config" / "auth_secrets.json"),
        "JARVIS_MODEL_CONFIG_LEGACY_DB": str(data_dir / "data" / "model_registry.sqlite3"),
        "JARVIS_MODEL_CONFIG_KEY_FILE": str(data_dir / "data" / "model_config.key"),
        "CONVERSATION_DB_PATH": str(data_dir / "conversation_store.db"),
        "AUDIT_DB_PATH": str(data_dir / "audit_store.db"),
        "AUDIT_DB_BACKUP_PATH": str(data_dir / "audit_store.db.backup"),
        "JARVIS_JWT_REVOCATION_DB": str(data_dir / "jarvis_jwt_revocation.db"),
        "MEMORY_DB_PATH": str(data_dir / "memory_store.db"),
        "PERSONAL_CONTEXT_DB_PATH": str(data_dir / "personal_context.db"),
        "JARVIS_KNOWLEDGE_DB": str(data_dir / "data" / "knowledge_vectors.sqlite3"),
        "JARVIS_ALERTS_STORE_PATH": str(data_dir / "data" / "observability" / "alerts.json"),
    }


def clean_env_base() -> Dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("JARVIS_")
        and key
        not in {
            "CONVERSATION_DB_PATH", "AUDIT_DB_PATH", "AUDIT_DB_BACKUP_PATH",
            "MEMORY_DB_PATH", "PERSONAL_CONTEXT_DB_PATH", "PORT",
        }
    }
    env.update({
        "JARVIS_ENV": "development",
        "JARVIS_EMBEDDING_PROVIDER": "mock",
        "JARVIS_KNOWLEDGE_ALLOW_MOCK": "1",
        "JARVIS_ALLOW_REMOTE_RECOVERY": "0",
        "JARVIS_SECRET_KEY": "e2e-fixed-secret-key-for-backup-migration",
        "PYTHONUTF8": "1",
    })
    return env


class Instance:
    def __init__(
        self,
        root: Path,
        *,
        data_dir: Optional[Path] = None,
        pythonpath_extra: str = "",
        cwd: Optional[Path] = None,
    ) -> None:
        self.root = root
        self.data_dir = data_dir or (root / "data")
        self.cwd = cwd or REPO
        self.env = clean_env_base()
        self.env.update(data_path_env(self.data_dir))
        self.env["JARVIS_INSTANCE_DIR"] = str(root)
        self.env["JARVIS_LOG_DIR"] = str(root / "logs")
        if pythonpath_extra:
            existing = self.env.get("PYTHONPATH") or ""
            self.env["PYTHONPATH"] = os.pathsep.join(
                part for part in (pythonpath_extra, existing) if part
            )
        for path in (
            self.data_dir,
            self.data_dir / "workspace",
            self.data_dir / "config",
            self.data_dir / "data",
            root / "logs",
        ):
            path.mkdir(parents=True, exist_ok=True)
        # 与安装器一致：每个数据目录绑定自己的身份注册表签名密钥。
        # 不设置它，账号树/人类注册表会 fail-closed，重启后谁都登不进来。
        from src.common.integrity_key import ensure_integrity_key

        self.integrity_key = ensure_integrity_key(data_dir=self.data_dir)
        self.env["JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY"] = self.integrity_key
        self.log_path = root / "server.log"
        self.port = 0
        self.base = ""
        self.proc: Optional[subprocess.Popen] = None
        self._log = None

    def start(self) -> None:
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.env["PORT"] = str(self.port)
        self._log = open(self.log_path, "a", encoding="utf-8")
        self.proc = subprocess.Popen(
            [str(PY), "-m", "src.gateway.__main__"],
            cwd=str(self.cwd),
            env=self.env,
            stdout=self._log,
            stderr=subprocess.STDOUT,
        )
        deadline = time.time() + 150
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("gateway exited:\n" + self.tail())
            status, _ = request("GET", self.base + "/v1/health")
            if status == 200:
                return
            time.sleep(1)
        raise RuntimeError("gateway not ready:\n" + self.tail())

    def stop(self, *, cleanup: bool = False) -> None:
        if self.proc is not None and self.proc.poll() is None:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(self.proc.pid)],
                    capture_output=True,
                timeout=60)
            else:
                self.proc.terminate()
        try:
            if self.proc is not None:
                self.proc.wait(timeout=15)
        except Exception:  # noqa: BLE001
            if self.proc is not None:
                self.proc.kill()
        if self._log is not None:
            self._log.close()
        self.proc = None
        self._log = None
        if cleanup:
            shutil.rmtree(self.root, ignore_errors=True)

    def tail(self) -> str:
        try:
            return self.log_path.read_text(encoding="utf-8", errors="replace")[-8000:]
        except OSError:
            return ""


def local_session(inst: Instance) -> str:
    """现行唯一入口：回环 local-session 直达主人（同 ops drill
    3687119d2）。Origin 必须与网关同源端口。"""
    status, body = request(
        "POST",
        inst.base + "/v1/auth/local-session",
        {"client": "web"},
        headers={"Origin": inst.base},
    )
    if status != 200 or not body.get("access_token") \
            or body.get("principal") != OWNER:
        raise RuntimeError(f"local-session failed: {status} {body}")
    return str(body["access_token"])


# 兼容旧消费者（cli/cross-version/scale 仍 import 本模块）：旧
# login(inst, principal) 签名保留，但语义已是主人 local-session，
# principal 参数只作调用点标注，不再有密码登录面。
def login(inst: Instance, principal: str = OWNER) -> str:
    return local_session(inst)


# --------------------------------------------------------------------------- #
# 造数 / 核对
# --------------------------------------------------------------------------- #

def seed(inst: Instance) -> Dict[str, Any]:
    # 删除面负测：注册/密码登录路由已随 legacy12 删除，必须保持
    # 404（同 readable_export_e2e），不许靠复活旧面造数。
    for path, payload in (
        ("/v1/accounts/register",
         {"principal": "root1", "password": "x", "display_name": "x"}),
        ("/v1/auth/login", {"principal": OWNER, "secret": "x"}),
    ):
        status, _ = request("POST", inst.base + path, payload)
        assert status == 404, (path, status)
    root = local_session(inst)
    # 单人契约下 root/member 两视角合一为主人；保留双键返回形
    # 供 cli/cross-version/scale 旧消费者 import 不断，值同为主人
    # 令牌，造数计数与旧两层树等量（2 员工/2 模型/2 会话/
    # 3 记忆/2 知识/2 目标），不靠减量过关。
    member = root

    for name in ("root-staff", "member-staff"):
        status, body = request(
            "POST",
            inst.base + "/v1/employees",
            {"name": name, "agent_count": 1, "agent_types": ["planner"]},
            token=root,
        )
        assert status == 201, (status, body)

    status, root_model = request(
        "POST",
        inst.base + "/api/v2/model-hub/catalog",
        {
            # 当前产品口径：新建模型未「测试连接」前不能直接占默认位；
            # 第一条模型会自动成为默认，所以这里不再传 is_default。
            "name": "root-migration-key", "provider": "mock", "model": "mock-1",
            "api_key": ROOT_KEY,
        },
        token=root,
    )
    assert status == 200, (status, root_model)
    status, member_model = request(
        "POST",
        inst.base + "/api/v2/model-hub/catalog",
        {
            "name": "member-migration-key", "provider": "mock", "model": "mock-1",
            "api_key": MEMBER_KEY,
        },
        token=root,
    )
    assert status == 200, (status, member_model)

    for session, model_id in (
        ("root-session", root_model.get("id")),
        ("member-session", member_model.get("id")),
    ):
        status, body = request(
            "POST",
            inst.base + "/v1/chat",
            {
                "message": f"{session} 的迁移前消息",
                "session_id": session,
                "model_id": model_id,
                "use_knowledge": False,
            },
            token=root,
        )
        assert status == 200, (status, body)

    for text in (
        "主人记忆：偏好深色主题。",
        "主人记忆：项目代号贾维斯。",
        "主人记忆：每周五提交周报。",
    ):
        status, body = request(
            "POST", inst.base + "/v1/memory/entries", {"text": text}, token=root
        )
        assert status == 201, (status, body)

    for text in (ROOT_DOC, MEMBER_DOC):
        status, body = request(
            "POST", inst.base + "/v1/knowledge/documents", {"text": text}, token=root
        )
        assert status == 200, (status, body)

    goal_ids: Dict[str, str] = {}
    for principal, text in (
        ("root1", "整理主人迁移验证清单甲"),
        ("member1", "整理主人迁移验证清单乙"),
    ):
        status, body = request(
            "POST",
            inst.base + "/v1/goals",
            {"natural_language": text, "background": True},
            token=root,
        )
        assert status == 200, (status, body)
        goal = body.get("goal") or body
        goal_ids[principal] = str(goal.get("id") or goal.get("goal_id") or "")
    _wait_kernel_memory(inst)
    time.sleep(2)
    return {
        "root": root,
        "member": member,
        "root_model_id": root_model.get("id"),
        "member_model_id": member_model.get("id"),
        "goal_ids": goal_ids,
    }


def _wait_kernel_memory(inst: Instance, timeout: float = 30.0) -> int:
    """等内核记忆写完（会话/目标收尾可能异步），否则快照会少算后到的记忆。"""
    path = inst.data_dir / "memory_store.db"
    deadline = time.time() + timeout
    last = -1
    stable = 0.0
    while time.time() < deadline:
        try:
            # Readonly poll of the live gateway DB; a missing DB
            # raises (count=-1) instead of being created empty.
            connection = connect_sqlite_readonly(path, timeout=5)
            try:
                count = int(
                    connection.execute(
                        "SELECT COUNT(*) FROM memory_entries"
                    ).fetchone()[0]
                )
            finally:
                connection.close()
        except sqlite3.Error:
            count = -1
        if count > 0 and count == last:
            stable += 0.4
            if stable >= 1.6:
                return count
        else:
            stable = 0.0
        last = count
        time.sleep(0.4)
    return last


def _flatten_tree(node: Any) -> List[str]:
    principals: List[str] = []
    if isinstance(node, dict):
        principal = str(node.get("principal") or "")
        if principal:
            principals.append(principal)
        for child in node.get("children") or []:
            principals.extend(_flatten_tree(child))
    elif isinstance(node, list):
        for child in node:
            principals.extend(_flatten_tree(child))
    return principals


def snapshot(inst: Instance, token: str) -> Dict[str, Any]:
    statuses: Dict[str, Any] = {}
    # 单人契约：无账号树列表面，主人身份以 /v1/auth/me 为准。
    status, body = request("GET", inst.base + "/v1/auth/me", token=token)
    statuses["accounts"] = (
        [str(body.get("principal"))] if status == 200 else []
    )
    statuses["is_root"] = bool(body.get("is_root")) if status == 200 else False
    status, body = request("GET", inst.base + "/v1/employees", token=token)
    statuses["employees"] = sorted(
        item.get("name") for item in body.get("employees") or []
    )
    status, body = request("GET", inst.base + "/v1/goals", token=token)
    statuses["goals"] = sorted(
        str(item.get("id")) for item in body.get("goals") or []
    )
    status, body = request("GET", inst.base + "/v1/memory/entries?scope=self", token=token)
    statuses["memory"] = sorted(
        str(item.get("text")) for item in body.get("entries") or []
    )
    status, body = request("GET", inst.base + "/v1/chat/sessions", token=token)
    statuses["sessions"] = sorted(body.get("sessions") or [])
    status, body = request("GET", inst.base + "/v1/knowledge/documents", token=token)
    statuses["knowledge"] = sorted(
        str(item.get("document_id")) for item in body.get("documents") or []
    )
    status, body = request("GET", inst.base + "/api/v2/model-hub/catalog", token=token)
    # 只比配置行名：Key 不随包，导入后 status 由 ok 变 missing
    # 是现行契约，status 本身在主流程单独强断言，不进快照等式。
    statuses["models"] = sorted(
        str(item.get("name")) for item in body.get("models") or []
    )
    return statuses


def tree_principals(inst: Instance, token: str) -> List[str]:
    """单人契约下「树」只剩主人一人；以 auth/me 实查，不靠旧路由。"""
    status, body = request("GET", inst.base + "/v1/auth/me", token=token)
    if status != 200 or not body.get("is_root"):
        return []
    return [str(body.get("principal") or "")]


# --------------------------------------------------------------------------- #
# 结果表
# --------------------------------------------------------------------------- #

class Table:
    def __init__(self) -> None:
        self.rows: List[Tuple[str, str, str, str]] = []

    def add(self, item: str, before: Any, after: Any, consistent: bool) -> None:
        self.rows.append(
            (item, str(before), str(after), "✅ 一致" if consistent else "❌ 不一致")
        )

    def render(self) -> str:
        widths = [max(len(row[i]) for row in self.rows + [("项目", "导出前", "导入后", "一致否")])
                  for i in range(4)]
        line = " | ".join(
            label.ljust(widths[i]) for i, label in enumerate(("项目", "导出前", "导入后", "一致否"))
        )
        sep = "-+-".join("-" * width for width in widths)
        body = "\n".join(
            " | ".join(value.ljust(widths[i]) for i, value in enumerate(row))
            for row in self.rows
        )
        return f"{line}\n{sep}\n{body}"


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #

def main() -> int:
    # 确定性目录名：mkdtemp 随机后缀偶发 invalid data directory
    # 形状拒绝（Actions 实证），与 routes-diff 同类。
    tmp = Path(tempfile.gettempdir()) / "jarvis-backup-migration"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    table = Table()
    failures: List[str] = []
    checks: Dict[str, bool] = {}

    def check(name: str, condition: bool, detail: str = "") -> None:
        checks[name] = bool(condition)
        if not condition:
            failures.append(name + (f" ({detail})" if detail else ""))
            print(f"[FAIL] {name} {detail}")

    a = b = c = d = e = None
    try:
        # ---------------- A: 造数 ----------------
        a = Instance(tmp / "a")
        a.start()
        tokens_a = seed(a)
        before_root = snapshot(a, tokens_a["root"])
        check("A 单人主人（root 节点）", tree_principals(a, tokens_a["root"]) == [OWNER],
              str(tree_principals(a, tokens_a["root"])))

        status, exported_all = request(
            "POST", a.base + "/v1/owner/backup/export",
            {"scope": "all", "passphrase": PASSPHRASE}, token=tokens_a["root"],
        )
        check("主人 scope=all 导出 200", status == 200, str(exported_all)[:300])
        status, exported_self = request(
            "POST", a.base + "/v1/owner/backup/export",
            {"scope": "self", "passphrase": PASSPHRASE}, token=tokens_a["root"],
        )
        check("主人 scope=self 导出 200", status == 200, str(exported_self)[:300])
        bundle_all = exported_all.get("bundle") or {}
        bundle_self = exported_self.get("bundle") or {}
        print("ACCEPTANCE_RESTORE_HASH_EVIDENCE bundle_sha256="
              + hashlib.sha256(str(bundle_all.get("payload") or "")
                               .encode("ascii")).hexdigest())

        # ---------------- 2. 权限边界（解包核对） ----------------
        from src.kernels.identity._backup import decrypt_bundle

        payload_all = decrypt_bundle(bundle_all, PASSPHRASE)
        payload_self = decrypt_bundle(bundle_self, PASSPHRASE)
        text_self = json.dumps(payload_self, ensure_ascii=False)
        self_accounts = sorted(
            str(item.get("principal")) for item in payload_self.get("identity", {}).get("accounts", [])
        )
        check("self 包只含主人账号", self_accounts == [OWNER], str(self_accounts))
        check("self 包不含任何 Key 明文", ROOT_KEY not in text_self and MEMBER_KEY not in text_self)
        check("self 包无 Key 密文（Key 不随包）", "api_key_enc" not in text_self)
        self_employee_owners = {
            str(item.get("owner_account_id") or "") for item in payload_self.get("employees") or []
        }
        check("self 包员工只含主人", self_employee_owners <= {OWNER, ""},
              str(self_employee_owners))
        self_goal_owners = {
            str(item.get("owner_account_id") or "") for item in (payload_self.get("goals") or {}).values()
        }
        check("self 包目标只含主人", self_goal_owners <= {OWNER, ""}, str(self_goal_owners))
        self_knowledge_owners = set()
        for row in (payload_self.get("knowledge") or {}).get("vectors") or []:
            metadata = json.loads(row.get("metadata") or "{}")
            self_knowledge_owners.add(str(metadata.get("owner_account_id") or ""))
        check("self 包知识库只含主人", self_knowledge_owners <= {OWNER, ""},
              str(self_knowledge_owners))

        text_all = json.dumps(payload_all, ensure_ascii=False)
        check("all 包只含主人（单人契约）", sorted(
            str(item.get("principal")) for item in payload_all.get("identity", {}).get("accounts", [])
        ) == [OWNER])
        check("all 包无 Key 密文/保险箱（Key 不随包）",
              "api_key_enc" not in text_all
              and not (payload_all.get("models") or {}).get("key_vault"))
        check("all 包不含任何 Key 明文",
              ROOT_KEY not in text_all and MEMBER_KEY not in text_all)
        check("回执：Key 不随包", exported_all.get("member_keys_included") is False
              and (exported_all.get("manifest") or {}).get("model_keys_exported") == 0)
        check("回执：模型主密钥未导出", exported_all.get("key_material_included") is False)

        # ---------------- 失败路径：已有数据 ----------------
        status, body = request(
            "POST", a.base + "/v1/owner/backup/import",
            {"bundle": bundle_all, "passphrase": PASSPHRASE},
        )
        check("导入已有数据实例被拒 409", status == 409, f"{status} {body}")
        check("已有数据实例状态未变", tree_principals(a, tokens_a["root"]) == [OWNER])

        # ---------------- B: 全新目录导入 ----------------
        b = Instance(tmp / "b")
        b.start()
        status, body = request(
            "POST", b.base + "/v1/owner/backup/import",
            {"bundle": bundle_all, "passphrase": WRONG},
        )
        check("错误口令被拒 400", status == 400, f"{status} {body}")

        tampered = json.loads(json.dumps(bundle_all))
        raw = bytearray(base64.b64decode(tampered["payload"]))
        raw[len(raw) // 2] ^= 0x01
        tampered["payload"] = base64.b64encode(bytes(raw)).decode("ascii")
        status, body = request(
            "POST", b.base + "/v1/owner/backup/import",
            {"bundle": tampered, "passphrase": PASSPHRASE},
        )
        check("篡改一个字节被拒 400", status == 400, f"{status} {body}")

        corrupt = json.loads(json.dumps(bundle_all))
        corrupt["payload"] = "!!!not-base64!!!"
        status, body = request(
            "POST", b.base + "/v1/owner/backup/import",
            {"bundle": corrupt, "passphrase": PASSPHRASE},
        )
        check("损坏包被拒 400", status == 400, f"{status} {body}")

        status, imported = request(
            "POST", b.base + "/v1/owner/backup/import",
            {"bundle": bundle_all, "passphrase": PASSPHRASE},
        )
        check("全新目录导入 200", status == 200, f"{status} {imported}")
        check("导入回执知识库文档数=2",
              ((imported.get("manifest") or {}).get("knowledge") or {}).get("documents") == 2,
              str((imported.get("manifest") or {}).get("knowledge")))
        check("导入回执员工数=源端",
              (imported.get("manifest") or {}).get("employees")
              == (exported_all.get("manifest") or {}).get("employees"),
              f"{(imported.get('manifest') or {}).get('employees')} vs "
              f"{(exported_all.get('manifest') or {}).get('employees')}")
        check("导入回执目标数=2", (imported.get("manifest") or {}).get("goals") == 2,
              str((imported.get("manifest") or {}).get("goals")))

        b.stop()
        b.start()  # 重启：证明不是内存态
        tokens_b_root = local_session(b)  # 主人身份跨机直达
        after_root = snapshot(b, tokens_b_root)

        table.add("账号（主人）", before_root["accounts"], after_root["accounts"],
                  before_root["accounts"] == after_root["accounts"])
        table.add("员工（主人）", before_root["employees"], after_root["employees"],
                  before_root["employees"] == after_root["employees"])
        table.add("目标（主人）", len(before_root["goals"]), len(after_root["goals"]),
                  len(after_root["goals"]) == 2)
        table.add("记忆（主人 self）", len(before_root["memory"]), len(after_root["memory"]),
                  before_root["memory"] == after_root["memory"])
        table.add("会话（主人）", before_root["sessions"], after_root["sessions"],
                  before_root["sessions"] == after_root["sessions"])
        table.add("知识库（主人）", len(before_root["knowledge"]), len(after_root["knowledge"]),
                  len(after_root["knowledge"]) == 2)

        status, root_models = request("GET", b.base + "/api/v2/model-hub/catalog", token=tokens_b_root)
        root_model_count = len(root_models.get("models") or [])
        table.add("模型配置（主人）", len(before_root["models"]),
                  root_model_count, before_root["models"] == after_root["models"])
        root_model_rows = root_models.get("models") or []
        check("导入后两条模型配置行保留、Key 须重填（不随包）",
              {row.get("name") for row in root_model_rows}
              == {"root-migration-key", "member-migration-key"}
              and all(row.get("api_key_status") == "missing"
                      and not row.get("api_key_set")
                      for row in root_model_rows),
              str(root_model_rows))

        b_root_key_path = Path(data_path_env(b.data_dir)["JARVIS_MODEL_CONFIG_KEY_FILE"])
        a_root_key_path = Path(data_path_env(a.data_dir)["JARVIS_MODEL_CONFIG_KEY_FILE"])
        # Key 不随包：新机要么尚未生成主密钥（懒生成，无 Key 可
        # 加密），要么是与源机不同的新密钥；绝不能是源机那把。
        check("新机未持有源机模型主密钥（未随包）",
              not b_root_key_path.is_file()
              or not a_root_key_path.is_file()
              or b_root_key_path.read_bytes()
              != a_root_key_path.read_bytes(),
              f"a_exists={a_root_key_path.is_file()} "
              f"b_exists={b_root_key_path.is_file()}")
        root_row = next(
            (row for row in root_model_rows if row.get("name") == "root-migration-key"), {}
        )
        check("导入后模型配置行保留", bool(root_row), str(root_model_rows[:2]))
        check("导入后 Key 状态 missing（须重填，不假装可用）",
              not root_row.get("api_key_set")
              and root_row.get("api_key_status") == "missing",
              str(root_row))
        status, health_emps = request("GET", b.base + "/v1/employees", token=tokens_b_root)
        check("导入后员工页不再 500", status == 200, f"{status} {str(health_emps)[:120]}")
        # 会话历史确实可见（不是只有会话名）
        status, history = request(
            "GET", b.base + "/v1/chat/history?session_id=root-session", token=tokens_b_root
        )
        check("导入后主人会话历史可读", status == 200 and len(history.get("history") or []) >= 2,
              f"{status} count={len(history.get('history') or [])}")

        # 知识库检索真的命中（向量 + FTS 都恢复）
        status, search = request(
            "POST", b.base + "/v1/knowledge/search",
            {"query": "ALPHA-ROOT-9527", "top_k": 3}, token=tokens_b_root,
        )
        hits = search.get("hits") or (search.get("retrieval") or {}).get("hits") or []
        check("导入后主人知识库可检索", status == 200 and bool(hits),
              f"{status} hits={len(hits)}")

        for item, before, after in (
            ("账号", before_root["accounts"], after_root["accounts"]),
            ("员工", before_root["employees"], after_root["employees"]),
            ("记忆", before_root["memory"], after_root["memory"]),
            ("会话", before_root["sessions"], after_root["sessions"]),
        ):
            check(f"B 核对 {item}", before == after, f"{before} -> {after}")

        # ---------------- C: 磁盘满注入 + 重试 ----------------
        fault_dir = tmp / "fault"
        fault_dir.mkdir()
        (fault_dir / "active").write_text("1", encoding="utf-8")
        (fault_dir / "sitecustomize.py").write_text(
            '''
import sqlite3 as _sqlite3
_orig_connect = _sqlite3.connect
import os as _os

class _DiskFullProxy:
    def __init__(self, conn):
        self._conn = conn
    def execute(self, sql, *args, **kwargs):
        lower = str(sql).lstrip().lower()
        if _os.path.exists(_FLAG) and lower.startswith("insert"):
            raise _sqlite3.OperationalError("database or disk is full")
        return self._conn.execute(sql, *args, **kwargs)
    def __getattr__(self, name):
        return getattr(self._conn, name)
    def __enter__(self):
        self._conn.__enter__()
        return self
    def __exit__(self, *exc):
        return self._conn.__exit__(*exc)

def connect(*args, **kwargs):
    conn = _orig_connect(*args, **kwargs)
    path = str(args[0]) if args else str(kwargs.get("database") or "")
    if path.endswith("account_memory.sqlite3"):
        return _DiskFullProxy(conn)
    return conn

_FLAG = r"%s"
_sqlite3.connect = connect
''' % str(fault_dir / "active"),
            encoding="utf-8",
        )
        d = Instance(tmp / "d", pythonpath_extra=str(fault_dir))
        d.start()
        status, body = request(
            "POST", d.base + "/v1/owner/backup/import",
            {"bundle": bundle_all, "passphrase": PASSPHRASE},
        )
        check("磁盘满导入返回 507", status == 507, f"{status} {body}")
        # 未认领证据：身份文件里没有主人账号落盘（local-session
        # 会预建主人，故此处绝不能先调它再重试导入）。
        identities_path = Path(
            data_path_env(d.data_dir)["JARVIS_HUMAN_IDENTITIES_FILE"])
        claimed = False
        if identities_path.is_file():
            try:
                doc = json.loads(identities_path.read_text(encoding="utf-8"))
                claimed = bool(doc.get("accounts"))
            except ValueError:
                claimed = True
        check("磁盘满后未认领主人身份（可重试）", not claimed,
              f"claimed={claimed}")
        (fault_dir / "active").unlink()
        status, retried = request(
            "POST", d.base + "/v1/owner/backup/import",
            {"bundle": bundle_all, "passphrase": PASSPHRASE},
        )
        check("清理磁盘后同一包可重试成功", status == 200, f"{status} {retried}")
        d.stop()

        # ---------------- 4. 换机：整目录拷贝 + marker ----------------
        a.stop()
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "launch_installed", REPO / "scripts" / "launch_installed.py"
        )
        launcher = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(launcher)

        original_marker = launcher.DATA_DIR_MARKER
        migrated_root = tmp / "installed" / "migrated-data"
        shutil.copytree(a.data_dir, migrated_root)
        marker = tmp / "installed" / "data-dir.txt"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_bytes(b"\xef\xbb\xbf" + str(migrated_root).encode("utf-8") + b"\r\n")
        launcher.DATA_DIR_MARKER = marker
        data_dir_env_names = {launcher.DATA_DIR_ENV}
        old_env = {key: os.environ.get(key) for key in data_dir_env_names}
        for key in data_dir_env_names:
            os.environ.pop(key, None)
        try:
            resolved = launcher._data_dir()  # noqa: SLF001 - 验收真实解析路径
        finally:
            launcher.DATA_DIR_MARKER = original_marker
            for key, value in old_env.items():
                if value is not None:
                    os.environ[key] = value
        check("marker 指向新数据目录", resolved == migrated_root.resolve(),
              f"{resolved} != {migrated_root.resolve()}")

        e = Instance(tmp / "e", data_dir=resolved)
        e.start()
        tokens_e_root = local_session(e)
        tree_e = tree_principals(e, tokens_e_root)
        mem_e = request("GET", e.base + "/v1/memory/entries?scope=self", token=tokens_e_root)[1]
        know_e = request("GET", e.base + "/v1/knowledge/documents", token=tokens_e_root)[1]
        goals_e = request("GET", e.base + "/v1/goals", token=tokens_e_root)[1]
        emp_e = request("GET", e.base + "/v1/employees", token=tokens_e_root)[1]
        table.add("换机：主人直达", OWNER, bool(tokens_e_root),
                  bool(tokens_e_root))
        table.add("换机：主人身份", before_root["accounts"], tree_e,
                  tree_e == before_root["accounts"])
        table.add("换机：记忆", len(before_root["memory"]),
                  len(mem_e.get("entries") or []),
                  len(mem_e.get("entries") or []) == len(before_root["memory"]))
        table.add("换机：知识库", 2, len(know_e.get("documents") or []),
                  len(know_e.get("documents") or []) == 2)
        table.add("换机：目标", 2, len(goals_e.get("goals") or []),
                  len(goals_e.get("goals") or []) == 2)
        table.add("换机：员工", len(before_root["employees"]),
                  len(emp_e.get("employees") or []),
                  len(emp_e.get("employees") or []) == len(before_root["employees"]))

        print("\n" + table.render() + "\n")
        if failures:
            print("未通过项：")
            for failure in failures:
                print(" - " + failure)
            return 1
        print("全部通过")
        return 0
    finally:
        for inst in (a, b, c, d, e):
            if inst is not None:
                inst.stop(cleanup=False)
        if os.environ.get("JARVIS_KEEP_E2E_DIR") != "1":
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            print(f"保留临时目录：{tmp}")


if __name__ == "__main__":
    raise SystemExit(main())
