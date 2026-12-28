"""version-check d guards: residual exact/secret/unbounded shapes."""
import pytest

from src.common.version_value import (
    judged_counter_version, judged_schema_version_text,
    judged_strict_version_text, judged_version_text, latest_version_name)


def test_version_text_secret_and_huge_segments():
    assert judged_version_text(
        "1.0+sk-proj-" + "A" * 32) is None
    assert judged_version_text("9" * 100 + ".0") is None
    assert judged_version_text("1.0") == "1.0"
    assert judged_strict_version_text(".".join(["1"] * 60)) is None
    assert judged_strict_version_text("1.2.3") == "1.2.3"


def test_latest_exact_container_and_cap():
    class EvilList(list):
        def __iter__(self):
            yield "999.0.0"
    assert latest_version_name(EvilList(["1.0.0"])) is None
    assert latest_version_name(["1.0.0"] * 10001) is None
    assert latest_version_name(["1.0.0", "2.0.0"]) == "2.0.0"


def test_counter_flags_and_maximum_exact():
    assert judged_counter_version("1", allow_text="false") is None
    assert judged_counter_version("1", allow_text=True) == 1
    assert judged_schema_version_text("1", "x") is None
    assert judged_schema_version_text("1", True) is None
    assert judged_schema_version_text("1", 3) == 1


def test_migration_version_exact_no_echo():
    from src.gateway.a2b import MIGRATION_FORMAT, import_migration
    for bad in (1.9, True, "1"):
        with pytest.raises(ValueError):
            import_migration(
                {"format": MIGRATION_FORMAT, "version": bad}, "owner")
    secret = "sk-proj-" + "B" * 32
    with pytest.raises(ValueError) as exc:
        import_migration(
            {"format": MIGRATION_FORMAT, "version": secret}, "owner")
    assert secret not in str(exc.value)


def test_org_template_schema_fact_exact():
    # Fact extraction must not truncate 1.9/True/"1" into schema 1;
    # the TS verdict then rejects with schema_version code.
    from src.gateway.org_templates import _validate_payload, TEMPLATE_KIND
    def payload(schema):
        return {"kind": TEMPLATE_KIND, "schema_version": schema,
                "template": {"name": "t", "root": {"key": "a",
                                                   "name": "A",
                                                   "kind": "company"}}}
    assert _validate_payload(payload(1))["schema_version"] == 1
    for bad in (1.9, True, "1"):
        with pytest.raises(Exception) as exc:
            _validate_payload(payload(bad))
        assert "schema_version" in str(exc.value)
