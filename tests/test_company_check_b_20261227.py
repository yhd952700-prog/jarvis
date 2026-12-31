"""company-check-b guards: shadow company/layout/ownership shapes."""
import pytest

from src.company_space.store import (
    CompanySpaceStore, DuplicateCompanyName,
    assert_ownership_space_exists, validate_office_layout)
from src.common.space_value import company_name_key


@pytest.fixture()
def store(tmp_path, monkeypatch):
    db = str(tmp_path / "company.db")
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB", db)
    s = CompanySpaceStore(db)
    yield s
    s.close()


def test_homoglyph_company_name_is_duplicate(store):
    store.create_company("Acme", "alice")
    for shadow in ("Аcme", "Ａcme", "Acme ", "Ácme".replace("Á", "Á")):
        # NFD accent spelling is the same name; homoglyph/fullwidth too
        if shadow.startswith("Á"):
            store.create_company("Ácme", "bob")
            with pytest.raises(DuplicateCompanyName):
                store.create_company(shadow, "bob")
        else:
            with pytest.raises(DuplicateCompanyName):
                store.create_company(shadow, "alice")
    assert company_name_key("Аcme") == company_name_key("Acme")
    assert company_name_key("Café") == company_name_key("Cafe")
    assert company_name_key("!!!") == ""


def test_shadow_forbidden_and_secret_layout_refused(store):
    for layout in (
            {"zones": {"employee​": {"x": 1}}},
            {"zones": {"ｅmployee": 1}},
            {"zones": {"еmployee": 1}},
            {"zones": {"emp loyee": 1}},
            {"style": "sk- abcdefghijklmnopqrstuvwx"},
            {"style": "hello​world"},
            {"zones": {"meeting": "sk-abcdefghijklmnopqrstuvwx"}},
    ):
        with pytest.raises(ValueError):
            validate_office_layout(layout)
    ok = validate_office_layout(
        {"style": "café", "zones": {"meeting": True}})
    assert ok["style"] == "café"
    # deep nesting refuses cleanly, never RecursionError
    deep, cur = {}, None
    cur = deep
    for _ in range(2000):
        cur["zones"] = {}
        cur = cur["zones"]
    with pytest.raises(ValueError):
        validate_office_layout(deep)


def test_secret_layout_update_never_lands(store):
    c = store.create_company("Acme", "alice")
    off = store.get_office(c["company_id"])
    with pytest.raises(ValueError):
        store.update_office_layout(
            c["company_id"],
            {"style": "sk- abcdefghijklmnopqrstuvwx"},
            off["version"], "alice")
    after = store.get_office(c["company_id"])
    assert after["version"] == off["version"]
    assert after["layout"]["style"] == "standard"


def test_shadow_ownership_keys_never_bypass(store):
    c = store.create_company("Acme", "alice")
    assert assert_ownership_space_exists(
        {"space_id": c["space_id"]}, ["alice"])["space_id"] \
        == c["space_id"]
    for meta in (
            {"space_id​": c["space_id"]},
            {"SPACE_ID": c["space_id"]},
            {"space_id": c["space_id"], "company_id​": "co-fake"},
            {"space_id": c["space_id"], "agent_id​": "bot-fake"},
    ):
        with pytest.raises(LookupError):
            assert_ownership_space_exists(meta, ["alice"])

    class Evil(dict):
        def get(self, key, default=None):
            raise RuntimeError("sk-abcdefghijklmnopqrstuvwx")

    assert assert_ownership_space_exists(
        Evil(space_id=c["space_id"]), ["alice"])["space_id"] \
        == c["space_id"]


def test_garbage_binding_does_not_block_delete(store):
    c = store.create_company("Beta", "alice")
    store._conn.execute(
        "INSERT INTO bot_bindings VALUES(?,?,?,?,?)",
        ("!!!", c["company_id"], c["space_id"], "", 0))
    store._conn.commit()
    assert store.bots_in_space(c["space_id"]) == []
    assert store.delete_company(c["company_id"], ["alice"]) is True
    assert store.get_company(c["company_id"], ["alice"]) is None


def test_ensure_actor_and_template_garbage_refused(store):
    c = store.create_company("Acme", "alice")
    for actor in ("role:admin", "sk-abcdefghijklmnopqrstuvwx"):
        with pytest.raises(ValueError):
            store.ensure_office(c["company_id"], actor)
    off = store.get_office(c["company_id"])
    with pytest.raises(ValueError):
        store.update_office_layout(
            c["company_id"], {}, off["version"], "alice",
            template=["default"])
    # legitimate ensure still works and audits the real actor
    assert store.ensure_office(c["company_id"], "alice")
    actors = [r[0] for r in store._conn.execute(
        "SELECT actor FROM space_audit ORDER BY rowid")]
    assert "system" not in actors[-1:]
