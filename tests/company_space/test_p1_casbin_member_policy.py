"""P1 回归锁定（2026-12-18 审计后端第 1、6 项）：

1. Casbin 命名空间碰撞：principal 名 role:admin/role:owner 以
   viewer 身份不得过 admin/owner 门（principal: 前缀 + 双判交集
   + 创建/加成员拒 role: 前缀名）。
2. 两套成员管理 API 授权收敛：company-spaces 面加成员验 principal
   存在、授 owner/删公司仅 owner，与主面共用同一校验函数；
   正常 owner 流程不破。
"""
import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from src.common.principal_names import is_reserved_role_principal
from src.company_space import (SPACE_ADMIN_ROLES, CompanySpaceStore,
                               IsolationError, _reset_company_space_store)
from src.company_space import casbin_decision
from src.company_space.member_policy import (
    MEMBER_MANAGER_ROLES, MemberPolicyError, validate_company_delete,
    validate_member_grant, validate_member_removal)
from src.workbench.store import _reset_workbench_store
from tests.auth_fixture import activate_response, create_member_response, login_response, register_response


@pytest.fixture(autouse=True)
def _member_policy_ts_core(monkeypatch):
    # 判定唯一权威在 TS 核（dual-engine 第七批 A）：注入 one-shot
    # 真核 transport，矩阵/网关两面都跑真判定，不 mock 裁定。
    from src.company_space import member_policy as _mp
    from src.dual_engine.member_policy import oneshot_client

    client = oneshot_client()
    monkeypatch.setattr(_mp, "_core_client", lambda: client)

PASSWORD = "test-password-123"


# ------------------------------------------------------------ 单元：谓词/策略
def test_reserved_role_principal_predicate():
    assert is_reserved_role_principal("role:admin")
    assert is_reserved_role_principal(" Role:Owner ")
    assert not is_reserved_role_principal("alice")
    assert not is_reserved_role_principal("myrole:admin")
    assert not is_reserved_role_principal("")


def test_member_policy_manager_roles_match_store():
    assert MEMBER_MANAGER_ROLES == SPACE_ADMIN_ROLES


def test_member_policy_grant_matrix():
    # 正常：owner 授 owner、admin 加 member 均放行
    validate_member_grant("owner", "alice", "owner", space_id="s1", target_exists=True)
    validate_member_grant("admin", "alice", "member", space_id="s1", target_exists=True)
    validate_member_grant("admin", "alice", "admin", space_id="s1", target_exists=True)
    # admin 授 owner 拒
    with pytest.raises(MemberPolicyError) as ei:
        validate_member_grant("admin", "alice", "owner", space_id="s1", target_exists=True)
    assert ei.value.status == 403
    # 不存在 principal 拒
    with pytest.raises(MemberPolicyError) as ei:
        validate_member_grant("owner", "ghost", "member",
                              space_id="s1", target_exists=False)
    assert ei.value.status == 404
    # role: 保留名拒（即使"存在"）
    with pytest.raises(MemberPolicyError) as ei:
        validate_member_grant("owner", "role:admin", "viewer",
                              space_id="s1", target_exists=True)
    assert ei.value.status == 422
    # admin 改 owner 成员拒；owner 改 owner 放行
    with pytest.raises(MemberPolicyError):
        validate_member_grant("admin", "boss", "member",
                              space_id="s1", target_exists=True, existing_role="owner")
    validate_member_grant("owner", "boss", "member",
                          space_id="s1", target_exists=True, existing_role="owner")
    # member/viewer 不能管成员
    with pytest.raises(MemberPolicyError):
        validate_member_grant("member", "alice", "member",
                              space_id="s1", target_exists=True)


def test_member_policy_removal_and_company_delete():
    validate_member_removal("admin", "alice", space_id="s1", existing_role="member")
    with pytest.raises(MemberPolicyError):
        validate_member_removal("admin", "boss", space_id="s1", existing_role="owner")
    validate_member_removal("owner", "boss", space_id="s1", existing_role="owner")
    validate_company_delete("owner", space_id="s1")
    with pytest.raises(MemberPolicyError) as ei:
        validate_company_delete("admin", space_id="s1")
    assert ei.value.status == 403


# ------------------------------------------------------------ store/Casbin
@pytest.fixture()
def store(tmp_path, monkeypatch):
    casbin_decision.reset_decision_cache()
    s = CompanySpaceStore(tmp_path / "cs.db")
    a = s.create_company("公司A", "boss")
    yield s, a
    s.close()
    casbin_decision.reset_decision_cache()


def _insert_legacy_member(store, space_id, principal, role):
    """绕过 add_member 直接落存量行（模拟修复前已存在的碰撞账号）。"""
    conn = sqlite3.connect(store.db_path)
    conn.execute("INSERT INTO space_memberships VALUES(?,?,?,?)",
                 (space_id, principal, role, time.time()))
    conn.commit()
    conn.close()


@pytest.mark.parametrize("evil", ["role:admin", "role:owner"])
def test_collision_principal_viewer_cannot_pass_admin_owner_gates(
        store, evil):
    s, a = store
    _insert_legacy_member(s, a["space_id"], evil, "viewer")
    # viewer 本职门可过
    assert s.resolve_space_context(
        a["space_id"], evil, ("viewer",)).role == "viewer"
    assert s.resolve_space_context(a["space_id"], evil).role == "viewer"
    # admin/owner 门绝不过（修复前 g 自匹配借角色主体名放行）
    for required in [("admin",), ("owner",), ("owner", "admin")]:
        with pytest.raises(IsolationError):
            s.resolve_space_context(a["space_id"], evil, required)
    # Casbin 单路同样不放行（principal: 前缀结构性隔离）
    memberships = s.list_memberships(evil)
    assert casbin_decision.casbin_decide(
        memberships, a["space_id"], evil, ("admin",),
        ("owner", "admin", "member", "viewer")) is False
    assert casbin_decision.casbin_decide(
        memberships, a["space_id"], evil, ("viewer",),
        ("owner", "admin", "member", "viewer")) is True


def test_store_rejects_reserved_member_and_admin_owner_grant(store):
    s, a = store
    with pytest.raises(ValueError):
        s.add_member(a["space_id"], "role:admin", "viewer", actor="boss")
    s.add_member(a["space_id"], "alice", "admin", actor="boss")
    s.add_member(a["space_id"], "bob", "member", actor="boss")
    # store 纵深：admin 授 owner / 改 owner / 删 owner 全拒
    with pytest.raises(IsolationError):
        s.add_member(a["space_id"], "carol", "owner", actor="alice")
    with pytest.raises(IsolationError):
        s.set_member_role(a["space_id"], "bob", "owner", actor="alice")
    with pytest.raises(IsolationError):
        s.set_member_role(a["space_id"], "boss", "member", actor="alice")
    with pytest.raises(IsolationError):
        s.remove_member(a["space_id"], "boss", actor="alice")
    # owner 正常授 owner 不破
    assert s.set_member_role(
        a["space_id"], "bob", "owner", actor="boss")["role"] == "owner"


def test_store_delete_company_owner_only(store):
    s, a = store
    s.add_member(a["space_id"], "alice", "admin", actor="boss")
    assert s.delete_company(a["company_id"], ["alice"]) is False
    assert s.get_company(a["company_id"], ["boss"]) is not None
    # admin 改名仍可（只收紧删公司）
    assert s.rename_company(a["company_id"], "公司A2", ["alice"])
    assert s.delete_company(a["company_id"], ["boss"]) is True


# ------------------------------------------------------------ 网关两面
@pytest.fixture
def client(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "p1-casbin-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    _reset_workbench_store(); _reset_company_space_store()
    casbin_decision.reset_decision_cache()
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    _reset_workbench_store(); _reset_company_space_store()
    casbin_decision.reset_decision_cache()


def _login(c, principal):
    r = login_response(principal=principal, secret=PASSWORD)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _make_member(c, h, principal):
    r = create_member_response(principal=principal, role="operator")
    assert r.status_code == 200, r.text
    r = activate_response(principal=principal, code=r.json()["activation_code"], password=PASSWORD)
    assert r.status_code == 200, r.text
    return _login(c, principal)


def test_account_creation_rejects_role_prefix(client):
    c = client
    # 建号 HTTP 路由已于批2删除：404/405（单段路径被 GET /{principal}
    # 模式吞成 405），role: 前缀也建不了号。
    for path, body in [
        ("/v1/accounts/register", {"principal": "role:owner", "password": PASSWORD}),
        ("/v1/accounts/self-register", {"principal": "role:member", "password": PASSWORD}),
        ("/v1/accounts", {"principal": "role:admin"}),
    ]:
        r = c.post(path, json=body)
        assert r.status_code in (404, 405), (path, r.text)
    # 内核保留名判定仍在（夹具/内部建号走同一道门）。
    from src.kernels.identity import _accounts, normalize_principal
    from src.kernels.identity import _reject_reserved_role_principal
    for evil in ["role:admin", "human:role:owner", "Role:Admin", "role:member"]:
        with pytest.raises(_accounts.AccountError):
            _reject_reserved_role_principal(normalize_principal(evil))

def test_company_spaces_member_authorization_converged(client):
    c = client
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code == 200, r.text
    h = _login(c, "boss")
    alice = _make_member(c, h, "alice")
    _make_member(c, h, "bob")
    comp = c.post("/v1/companies", json={"name": "公司A"},
                  headers=h).json()["company"]
    sid, cid = comp["space_id"], comp["company_id"]
    # owner 加 alice=admin、bob=viewer 正常流程不破
    r = c.post(f"/v1/company-spaces/{sid}/members",
               json={"principal_id": "alice", "role": "admin"}, headers=h)
    assert r.status_code == 201, r.text
    r = c.post(f"/v1/company-spaces/{sid}/members",
               json={"principal_id": "bob", "role": "viewer"}, headers=h)
    assert r.status_code == 201, r.text
    # admin 加不存在 principal 拒（任意字符串不再可加）
    r = c.post(f"/v1/company-spaces/{sid}/members",
               json={"principal_id": "ghost-xyz", "role": "member"},
               headers=alice)
    assert r.status_code == 404, r.text
    # admin 加 role: 保留名拒
    r = c.post(f"/v1/company-spaces/{sid}/members",
               json={"principal_id": "role:admin", "role": "viewer"},
               headers=alice)
    assert r.status_code == 422, r.text
    # owner 加不存在/保留名同样拒
    r = c.post(f"/v1/company-spaces/{sid}/members",
               json={"principal_id": "ghost-xyz", "role": "owner"},
               headers=h)
    assert r.status_code == 404, r.text
    # admin 授 owner 拒（改 bob 为 owner）
    r = c.patch(f"/v1/company-spaces/{sid}/members/bob",
                json={"role": "owner"}, headers=alice)
    assert r.status_code == 403, r.text
    # admin 改/删 owner 成员拒
    r = c.patch(f"/v1/company-spaces/{sid}/members/boss",
                json={"role": "member"}, headers=alice)
    assert r.status_code == 403, r.text
    r = c.delete(f"/v1/company-spaces/{sid}/members/boss", headers=alice)
    assert r.status_code == 403, r.text
    # admin 删公司拒，公司仍在
    r = c.delete(f"/v1/companies/{cid}", headers=alice)
    assert r.status_code == 403, r.text
    assert c.get(f"/v1/companies/{cid}", headers=h).status_code == 200
    # admin 管普通成员仍可（bob viewer->member）
    r = c.patch(f"/v1/company-spaces/{sid}/members/bob",
                json={"role": "member"}, headers=alice)
    assert r.status_code == 200, r.text
    # owner 授 owner、删公司正常流程不破
    r = c.patch(f"/v1/company-spaces/{sid}/members/bob",
                json={"role": "owner"}, headers=h)
    assert r.status_code == 200 and r.json()["member"]["role"] == "owner"
    r = c.delete(f"/v1/companies/{cid}", headers=h)
    assert r.status_code == 200, r.text


def test_main_space_face_shares_member_validation(client):
    c = client
    r = register_response(principal="boss", password=PASSWORD)
    assert r.status_code == 200, r.text
    h = _login(c, "boss")
    _make_member(c, h, "alice")
    space = c.post("/v1/spaces", json={"name": "主面空间"},
                   headers=h).json()["space"]
    sid = space["space_id"]
    # 主面加保留名/不存在者：中性 404（不泄露存在性）
    for target in ["role:admin", "ghost-xyz"]:
        r = c.post(f"/v1/spaces/{sid}/members",
                   json={"principal": target, "role": "member"},
                   headers=h)
        assert r.status_code == 404, (target, r.text)
    # 主面正常加成员不破
    r = c.post(f"/v1/spaces/{sid}/members",
               json={"principal": "alice", "role": "admin"}, headers=h)
    assert r.status_code == 201, r.text
