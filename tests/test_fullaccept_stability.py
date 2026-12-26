"""全面验收分片4（稳定性/安全）回归：异常输入、损坏状态、密钥落盘。

覆盖本片修复的缺陷：
- webhook 验签遇非 ASCII / None / bytes 输入抛 TypeError（500）而非拒绝；
- vault 单条损坏形状（未知 type / fields 非 dict / 时间戳非 str）
  拖垮整个列表（KeyError/AttributeError/TypeError 无码 500）；
- 前端 providers 旧明文 Key 加载剥离后不回写、损坏备份原样留存明文。
另锁定既有安全面：?api= 回环限制、secret_store 落盘无明文。
"""
from __future__ import annotations

import hashlib
import hmac
import json
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
from _ui2_adapter import write_adapter as _write_adapter


# ── webhook 验签异常输入 ─────────────────────────────────────────────

def test_telegram_non_ascii_secret_and_header():
    from src.ai.channels import verify_telegram_webhook

    # Telegram official secret charset is [A-Za-z0-9_-]{1,256}:
    # a non-ASCII configured secret reads as unconfigured
    # (fail-closed); a non-ASCII header against a valid secret
    # is rejected, never raised (compare_digest on non-ASCII
    # str raises TypeError, so comparison is by bytes).
    hdr = {"x-telegram-bot-api-secret-token": "s\u00e9cret"}
    assert verify_telegram_webhook(hdr, secret="s\u00e9cret") is False
    assert verify_telegram_webhook(hdr, secret="secret-1") is False
    assert verify_telegram_webhook(
        {"x-telegram-bot-api-secret-token": "secret-1"}, secret="secret-1"
    ) is True
    assert verify_telegram_webhook(None, secret="secret-1") is False
    assert verify_telegram_webhook({}, secret="") is False


def test_twilio_abnormal_inputs_rejected_not_raised():
    from src.ai.channels import verify_twilio_signature

    assert verify_twilio_signature("https://x", None, "sig",
                                   auth_token="tok") is False
    assert verify_twilio_signature("https://x", {}, None,
                                   auth_token="tok") is False
    assert verify_twilio_signature("https://x", {"a": 1}, "sïg",
                                   auth_token="tok") is False
    assert verify_twilio_signature("https://x", {}, "sig",
                                   auth_token="") is False


def test_slack_abnormal_inputs_rejected_not_raised():
    from src.integrations.base_adapter import AuthType, IntegrationConfig
    from src.integrations.slack_adapter import SlackAdapter

    adapter = SlackAdapter(IntegrationConfig(
        name="slack", base_url="https://slack.com/api",
        auth_type=AuthType.BEARER_TOKEN, api_key="x",
        webhook_secret="shh"))
    ts = str(int(time.time()))
    body = '{"type":"event"}'
    sig = "v0=" + hmac.new(
        b"shh", f"v0:{ts}:{body}".encode(), hashlib.sha256).hexdigest()
    assert adapter.verify_webhook_signature(body, sig, ts) is True
    assert adapter.verify_webhook_signature(body, None, ts) is False
    assert adapter.verify_webhook_signature(body, sig.encode(), ts) is False
    assert adapter.verify_webhook_signature(body, "v0=sïg", ts) is False
    assert adapter.verify_webhook_signature(None, sig, ts) is False
    old = str(int(time.time()) - 3600)
    old_sig = "v0=" + hmac.new(
        b"shh", f"v0:{old}:{body}".encode(), hashlib.sha256).hexdigest()
    assert adapter.verify_webhook_signature(body, old_sig, old) is False


def test_routine_webhook_secret_abnormal_inputs(tmp_path):
    from src.tasks.routines import RoutineStore

    store = RoutineStore(str(tmp_path / "routines.db"))
    assert store.verify_webhook_secret("nope", None) is False
    assert store.verify_webhook_secret("nope", "") is False
    assert store.verify_webhook_secret("nope", b"bytes") is False


# ── vault 损坏条目隔离 ───────────────────────────────────────────────

class _FakeStore:
    def __init__(self, data):
        self.data = data

    def get(self, key):
        return self.data.get(key)

    def list(self):
        return list(self.data)


def _entry(entry_id, **over):
    base = {"id": entry_id, "type": "login", "label": "x",
            "fields": {"username": "u", "password": "p"},
            "created_at": "2026-01-01", "updated_at": "2026-01-01"}
    base.update(over)
    return base


@pytest.mark.parametrize("bad", [
    _entry("bad", type="weird"),
    _entry("bad", fields="oops"),
    {k: v for k, v in _entry("bad").items() if k != "fields"},
    _entry("bad", created_at=123),
    _entry("bad", label=123),
])
def test_vault_corrupt_entry_isolated_from_list(bad):
    from fastapi import HTTPException

    from src.gateway import vault as V

    store = _FakeStore({
        V._store_key("good"): json.dumps(_entry("good")),
        V._store_key("bad"): json.dumps(bad),
    })
    corrupt: list = []
    entries = V._list_entries(store, corrupt)
    assert [e["id"] for e in entries] == ["good"]
    assert corrupt == ["bad"]
    assert V._public_view(entries[0], full=False)["fields"]["password"] != "p"
    # 单条直读仍 fail-closed 且带码，不是无码 KeyError。
    with pytest.raises(HTTPException) as exc:
        V._load_entry(store, "bad")
    assert exc.value.detail["code"] == "vault_entry_corrupt"


def test_vault_backend_unreadable_still_fail_closed():
    from src.gateway import vault as V
    from src.security.secret_store import SecretBackendUnavailable

    class Down:
        def get(self, key):
            raise RuntimeError("disk gone")

        def list(self):
            return [V._store_key("a")]

    with pytest.raises(SecretBackendUnavailable):
        V._list_entries(Down(), [])


# ── 密钥落盘无明文 ───────────────────────────────────────────────────

def test_secret_store_disk_has_no_plaintext(tmp_path):
    from src.security.secret_store import LocalEncryptedSecretStore

    secret = "PLAINTEXT-CANARY-9f27"
    store = LocalEncryptedSecretStore(str(tmp_path), passphrase="tmp-pass")
    store.set("vault/entry/a", json.dumps({"password": secret}))
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert secret.encode() not in path.read_bytes(), path
    # 重启恢复：新实例同口令读回，错口令 fail-closed。
    again = LocalEncryptedSecretStore(str(tmp_path), passphrase="tmp-pass")
    assert secret in again.get("vault/entry/a")
    from src.security.secret_store import SecretBackendUnavailable
    with pytest.raises(SecretBackendUnavailable):
        LocalEncryptedSecretStore(str(tmp_path), passphrase="wrong")


# ── 前端：?api= 回环 + localStorage 凭证剥离/备份脱敏 ───────────────

def _node(script: str) -> str:
    proc = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def test_api_param_loopback_only(tmp_path):
    script = r"""
const fs=require('fs'),vm=require('vm');
const src=fs.readFileSync(process.argv[1],'utf8');
const cases={
 'http://127.0.0.1:9999':'http://127.0.0.1:9999',
 'http://2130706433:9999':'http://127.0.0.1:9999',
 'http://[::1]:9999':'http://[::1]:9999',
 'https://evil.com':'','//evil.com':'','/\\evil.com':'',
 'http://127.0.0.1@evil.com':'','javascript:alert(1)':'',
 'http://0.0.0.0:9999':'','http://localhost.evil.com':'',
 'http://user:pass@127.0.0.1:9999':'','/api':'/api'};
let bad=0;
// fe26: apiBase is no longer exported (zero host consumers); the
// loopback normalization is observed end-to-end on the actual
// fetch URL connect() issues, which is strictly stronger.
(async()=>{
for(const [input,want] of Object.entries(cases)){
 let fetched=null;
 const s={console,URL,URLSearchParams,setTimeout,clearTimeout,
  AbortController,fetch:(u)=>{fetched=String(u);
   return Promise.reject(new Error('no'))}};
 s.window=s;s.self=s;
 s.location={search:'?live=1&api='+encodeURIComponent(input),
  origin:'http://127.0.0.1:8000',href:'http://127.0.0.1:8000/'};
 s.document={readyState:'complete',body:{appendChild(){}},
  getElementById:()=>null,
  createElement:()=>({style:{},setAttribute(){},appendChild(){},remove(){}}),
  addEventListener(){}};
 s.localStorage={getItem:()=>null,
  setItem(){throw new Error('adapter must not write localStorage')},
  removeItem(){}};
 s.sessionStorage=s.localStorage;
 vm.createContext(s);vm.runInContext(src,s);
 if('apiBase' in s.JarvisAdapter){console.log('EXPORTED',input);bad++}
 try{await s.JarvisAdapter.connect()}catch(e){}
 const got=fetched;
 const wantUrl=want+'/v1/auth/local-session';
 if(got!==wantUrl){console.log('MISMATCH',input,got,wantUrl);bad++}
}
process.exit(bad?1:0);
})();
"""
    proc = subprocess.run(
        ["node", "-e", script, str(_write_adapter(tmp_path))],
        capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_frontend_provider_secret_strip_and_corrupt_redaction():
    # 清理版现行锚点（等强退役）：地基 normProviders 剥离 + UI 加载
    # 再剥离，替代旧 _stripProviderSecrets/lsSaveJSON 标识。
    html = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
    # 地基：MH 键登记 normProviders，凭证字段全集逐个删除并标 changed，
    # changed 后回写清洗版（防旧明文长期躺 localStorage）。
    assert ('var CRED_KEYS = ["api_key", "apiKey", "key", "token", '
            '"access_token", "password", "secret"];') in html
    assert '"jarvis-ui8-modelhub-v1": { norm: normProviders' in html
    assert "if (k in p) { delete p[k]; changed = true; }" in html
    assert "lsSet(key, JSON.stringify(out.value));" in html
    # 坏条目隔离与备份均先脱敏；已有备份不覆盖（首份原文最可信）。
    assert 'isolate(bucket, "providers[" + i + "]", redactCreds(p, 0))' in html
    assert "text = JSON.stringify(redactCreds(JSON.parse(raw), 0))" in html
    assert 'out[k] = CRED_KEYS.indexOf(k) >= 0 ? "[redacted]"' in html
    assert "var bk = key + BACKUP_SUFFIX;" in html
    assert "if (lsGet(bk) != null) return;" in html
    # UI 加载再剥离：只留 credential.present，保存的即剥离后 providers。
    assert "delete q.api_key;delete q.apiKey;delete q.key;" in html
    assert "q.credential={present:!!(p.credential&&p.credential.present)" in html
    assert ("function saveProviders(){try{localStorage.setItem(MH_KEY,"
            "JSON.stringify(providers))}catch(e){}}") in html
    # 内嵌 adapter 段令牌不写任何 Web Storage（现行单文件入口）。
    start = html.index("/* adapter.js 内嵌")
    adapter = html[html.rindex("<script>", 0, start):
                   html.index("</script>", start)]
    assert "localStorage.setItem" not in adapter
    assert "sessionStorage.setItem" not in adapter
