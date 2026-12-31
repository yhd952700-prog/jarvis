"""P0 分片1：Space 双 store 收敛——/v1/spaces Adapter 读权威、
legacy 只读、回填幂等、跨 Space 拒绝、两公司隔离、重启保留。"""
import pytest

from src.company_space import CompanySpaceStore, DuplicateCompanyName
from src.spaces.adapter import (
    ConvergedSpaces, LegacySpaceReadOnly, converge_enabled,
    migrate_legacy_spaces)
from src.spaces.store import SpaceStore
from tests.auth_fixture import login_response, register_response


@pytest.fixture()
def auth(tmp_path):
    s = CompanySpaceStore(tmp_path / "company_space.db")
    yield s
    s.close()


@pytest.fixture()
def legacy(tmp_path):
    return SpaceStore(str(tmp_path / "spaces.db"))


def test_create_via_adapter_writes_authoritative_only(auth, legacy):
    ad = ConvergedSpaces(auth, legacy)
    view = ad.create_space("boss", "增长空间", intro="一起搞增长")
    # 形状与旧 /v1/spaces 一致 + 附加权威字段。
    assert view["name"] == "增长空间" and view["intro"] == "一起搞增长"
    assert view["owner"] == "boss" and view["source"] == "company_space"
    assert view["legacy"] is False and view["company_id"].startswith("co-")
    assert view["members"][0]["principal"] == "boss"
    assert view["members"][0]["role"] == "owner"
    assert view["tasks"] == []
    # 权威库真有公司+Space+membership；legacy 库零写入（无双权威）。
    assert auth.get_membership(view["space_id"], "boss")["role"] == "owner"
    assert legacy.list_spaces({"boss"}) == []
    # 同 owner 同名收紧为权威语义。
    with pytest.raises(DuplicateCompanyName):
        ad.create_space("boss", "增长空间")


def test_two_company_isolation_and_cross_space_denied(auth, legacy):
    ad = ConvergedSpaces(auth, legacy)
    a = ad.create_space("boss", "公司A空间")
    b = ad.create_space("other", "公司B空间")
    ad.add_member(a["space_id"], "alice", "member")
    # alice 只见 A；读 B 详情 None（网关 404 中性），列表不含 B。
    assert ad.get_space(b["space_id"], ["alice"]) is None
    assert [s["space_id"] for s in ad.list_spaces(["alice"])] == [a["space_id"]]
    # 跨 Space 任务不可见/不可改：B 的任务 id 在 A 下查不到。
    task_b = ad.add_task(b["space_id"], "B的事", "other")
    assert ad.get_task(task_b["item_id"], a["space_id"]) is None
    assert ad.update_task(task_b["item_id"], a["space_id"],
                          status="done") is None
    assert ad.delete_task(task_b["item_id"], a["space_id"]) is False
    assert ad.get_task(task_b["item_id"], b["space_id"])["status"] == "todo"
    # 任务墙落权威 space_records，不落 legacy space_tasks。
    assert auth.records(a["space_id"], "space_task") == []
    ad.add_task(a["space_id"], "A的事", "alice")
    assert len(auth.records(a["space_id"], "space_task")) == 1
    assert legacy.list_spaces({"boss", "other", "alice"}) == []


def test_member_task_lifecycle_and_owner_protection(auth, legacy):
    ad = ConvergedSpaces(auth, legacy)
    sp = ad.create_space("boss", "空间")
    sid = sp["space_id"]
    m = ad.add_member(sid, "alice", "member")
    assert m == {"space_id": sid, "principal": "alice", "role": "member",
                 "joined_at": m["joined_at"]}
    # 重复添加改角色（旧形状）；owner 不被降级。
    assert ad.add_member(sid, "alice", "admin")["role"] == "admin"
    assert ad.add_member(sid, "boss", "member")["role"] == "owner"
    assert ad.remove_member(sid, "boss") is False
    task = ad.add_task(sid, "做事", "alice", assignee="alice")
    assert task["status"] == "todo"
    done = ad.update_task(task["item_id"], sid, status="done")
    assert done["status"] == "done" and done["updated_at"] >= task["created_at"]
    with pytest.raises(ValueError):
        ad.update_task(task["item_id"], sid, status="nope")
    assert ad.delete_task(task["item_id"], sid) is True
    assert ad.remove_member(sid, "alice") is True
    assert ad.get_space(sid, ["alice"]) is None


def test_legacy_read_only_until_migrated(auth, legacy):
    old = legacy.create_space("boss", "老协作空间", intro="旧介绍")
    legacy.add_member(old["space_id"], "alice", "admin")
    legacy.add_task(old["space_id"], "老任务", "boss")
    ad = ConvergedSpaces(auth, legacy)
    view = ad.get_space(old["space_id"], ["boss"])
    assert view["source"] == "legacy" and view["legacy"] is True
    assert view["intro"] == "旧介绍" and len(view["tasks"]) == 1
    assert [s["space_id"] for s in ad.list_spaces(["boss"])] == [old["space_id"]]
    # 写一律拒绝（禁止双权威写入），legacy 数据原样。
    with pytest.raises(LegacySpaceReadOnly):
        ad.add_task(old["space_id"], "新任务", "boss")
    with pytest.raises(LegacySpaceReadOnly):
        ad.add_member(old["space_id"], "bob")
    with pytest.raises(LegacySpaceReadOnly):
        ad.delete_space(old["space_id"], ["boss"])
    assert len(legacy.get_space(old["space_id"])["tasks"]) == 1


def test_migrate_legacy_idempotent_and_alias(auth, legacy, tmp_path):
    old = legacy.create_space("boss", "老协作空间", intro="旧介绍")
    legacy.add_member(old["space_id"], "alice", "admin")
    t = legacy.add_task(old["space_id"], "老任务", "boss", assignee="alice")
    legacy.update_task(t["item_id"], old["space_id"], status="doing")
    path = str(tmp_path / "spaces.db")

    dry = migrate_legacy_spaces(auth, path, dry_run=True)
    assert dry["created"] == 1 and auth.list_spaces(["boss"]) == []

    r1 = migrate_legacy_spaces(auth, path)
    assert r1["created"] == 1 and r1["members_copied"] == 1
    assert r1["tasks_copied"] == 1
    r2 = migrate_legacy_spaces(auth, path)
    assert r2["created"] == 0 and r2["already_mapped"] == 1
    assert r2["members_copied"] == 0 and r2["tasks_copied"] == 0
    assert len(auth.list_companies("boss")) == 1

    ad = ConvergedSpaces(auth, legacy)
    # legacy id 别名解析到权威；list 只出现一次（权威行）。
    view = ad.get_space(old["space_id"], ["alice"])
    assert view["source"] == "company_space"
    assert view["legacy_space_id"] == old["space_id"]
    assert view["intro"] == "旧介绍"
    assert [(m["principal"], m["role"]) for m in view["members"]] == [
        ("boss", "owner"), ("alice", "admin")]
    assert view["tasks"][0]["item_id"] == t["item_id"]
    assert view["tasks"][0]["status"] == "doing"
    listing = ad.list_spaces(["boss"])
    assert [s["space_id"] for s in listing] == [view["space_id"]]
    # 映射后可写（落权威）；legacy 库仍原样未动。
    ad.add_task(old["space_id"], "新任务", "boss")
    assert len(legacy.get_space(old["space_id"])["tasks"]) == 1
    assert len(ad.get_space(old["space_id"], ["boss"])["tasks"]) == 2


def test_migrate_name_conflict_renamed_not_merged(auth, legacy, tmp_path):
    auth.create_company("同名", "boss")
    legacy.create_space("boss", "同名")
    report = migrate_legacy_spaces(auth, str(tmp_path / "spaces.db"))
    assert report["created"] == 1 and len(report["renamed"]) == 1
    assert len(auth.list_companies("boss")) == 2


def test_restart_retention(tmp_path):
    auth_path = tmp_path / "company_space.db"
    legacy = SpaceStore(str(tmp_path / "spaces.db"))
    old = legacy.create_space("boss", "老空间")
    auth = CompanySpaceStore(auth_path)
    ad = ConvergedSpaces(auth, legacy)
    sp = ad.create_space("boss", "新空间", intro="介绍")
    ad.add_member(sp["space_id"], "alice")
    ad.add_task(sp["space_id"], "任务", "boss")
    migrate_legacy_spaces(auth, str(tmp_path / "spaces.db"))
    auth.close()
    # 重开权威库：空间/成员/任务/介绍/legacy 映射全保留。
    auth2 = CompanySpaceStore(auth_path)
    ad2 = ConvergedSpaces(auth2, legacy)
    view = ad2.get_space(sp["space_id"], ["alice"])
    assert view["intro"] == "介绍" and len(view["tasks"]) == 1
    assert ad2.get_space(old["space_id"], ["boss"])["source"] == "company_space"
    auth2.close()


def test_converge_flag(monkeypatch):
    monkeypatch.delenv("JARVIS_SPACE_CONVERGE", raising=False)
    assert converge_enabled() is True
    monkeypatch.setenv("JARVIS_SPACE_CONVERGE", "0")
    # 正式包门2 定版：flag 不再复活 legacy 写路径，恒收敛。
    assert converge_enabled() is True


# ------------------------------------------------------------ 网关端到端
@pytest.fixture()
def client(tmp_path, monkeypatch):
    vals = {
        "JARVIS_HUMAN_IDENTITIES_BACKEND": "file",
        "JARVIS_HUMAN_IDENTITIES_FILE": str(tmp_path / "identities.json"),
        "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY": "space-converge-test-key",
        "JARVIS_AUTH_SECRETS_FILE": str(tmp_path / "auth_secrets.json"),
        "JARVIS_WORKBENCH_DB": str(tmp_path / "workbench.db"),
        "JARVIS_COMPANY_SPACE_DB": str(tmp_path / "company_space.db"),
        "JARVIS_SPACES_DB": str(tmp_path / "spaces.db"),
        "JARVIS_DATA_DIR": str(tmp_path / "data"),
    }
    for k, v in vals.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("JARVIS_SPACE_CONVERGE", raising=False)
    import src.kernels.identity as m
    monkeypatch.setattr(m, "_global_manager", None)
    from src.company_space import _reset_company_space_store
    from src.spaces import store as legacy_store
    from src.workbench.store import _reset_workbench_store
    _reset_workbench_store(); _reset_company_space_store()
    legacy_store._space_store = None
    # 预置一个 legacy 协作空间（boss 名下，未回填）。
    SpaceStore(str(tmp_path / "spaces.db")).create_space("boss", "老空间")
    from fastapi.testclient import TestClient
    from src.gateway.main import get_app
    with TestClient(get_app()) as c:
        yield c
    _reset_workbench_store(); _reset_company_space_store()
    legacy_store._space_store = None


def test_gateway_spaces_adapter_e2e(client):
    pw = "Space-Converge-Test-123!"
    assert register_response(principal="boss", password=pw).status_code == 200
    r = login_response(principal="boss", secret=pw)
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    # 建空间落权威：/v1/companies 同步可见同一 Space。
    r = client.post("/v1/spaces", json={"name": "甲空间", "intro": "甲"},
                    headers=h)
    assert r.status_code == 201, r.text
    sp = r.json()["space"]
    assert sp["source"] == "company_space" and sp["intro"] == "甲"
    companies = client.get("/v1/companies", headers=h).json()["companies"]
    # B30：首次触达 /v1/spaces 即自动回填预置 legacy 老空间，
    # 故权威公司表同时含新建甲空间与回填的老空间（各一个 Space）。
    assert {c["name"] for c in companies} == {"甲空间", "老空间"}
    assert sp["space_id"] in {c["space_id"] for c in companies}
    assert len(companies) == 2
    # 同名 409。
    r = client.post("/v1/spaces", json={"name": "甲空间"}, headers=h)
    assert r.status_code == 409
    assert "company_name_exists" in r.text or "同名" in r.text
    # 任务墙 CRUD 走权威。
    r = client.post(f"/v1/spaces/{sp['space_id']}/tasks",
                    json={"title": "做事"}, headers=h)
    assert r.status_code == 201, r.text
    item = r.json()["task"]
    r = client.patch(f"/v1/spaces/{sp['space_id']}/tasks/{item['item_id']}",
                     json={"status": "done"}, headers=h)
    assert r.json()["task"]["status"] == "done"
    # 列表含新建权威空间 + 已自动回填的老空间，形状不变且不重复。
    listing = client.get("/v1/spaces", headers=h).json()
    assert listing["count"] == 2
    by_name = {s["name"]: s for s in listing["spaces"]}
    assert by_name["甲空间"]["member_count"] == 1
    assert by_name["甲空间"]["task_count"] == 1
    assert by_name["老空间"]["legacy"] is False
    assert by_name["老空间"]["source"] == "company_space"
    assert by_name["老空间"]["member_count"] == 1
    assert by_name["老空间"]["task_count"] == 0
    # 回填后老空间可写，写落权威 Space（不再是 legacy 只读 409）。
    migrated_id = by_name["老空间"]["space_id"]
    r = client.post(f"/v1/spaces/{migrated_id}/tasks",
                    json={"title": "回填后任务"}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["task"]["space_id"] == migrated_id
    assert r.json()["task"]["title"] == "回填后任务"
    # 不存在的空间 404 中性。
    assert client.get("/v1/spaces/sp-nope", headers=h).status_code == 404
