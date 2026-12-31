"""zip-check-d 20261228 guards: residual new shapes.

Probe-proven (temp dirs only): backup labels carried variant/wrapped
second identities the member face already refused; wake extraction
planned a file ancestor beside its descendant and crashed mid-write
leaving a partial tree (zip and tar); encrypted / unknown-method
members crashed ``verify_bundle`` instead of reading as violations;
shadow (fullwidth) manifest/summary spellings bypassed or falsely
tripped the bundle identity checks and fullwidth/separated sensitive
member names evaded the forbidden-token scan.
"""
import io
import tarfile
import zipfile

from src.common.zip_value import backup_label_or_none, member_plan_or_none
from src.desktop.diagnostics import verify_bundle
from src.voice import wake


def _bundle(tmp_path, members):
    path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members:
            archive.writestr(name, data)
    return path


def test_backup_label_variant_wrapped_second_identity():
    for bad in ("alice•bob", "alice·bob", "alice│bob",
                "《alice》", "【alice】", "〖alice〗"):
        assert backup_label_or_none(bad) is None, bad
    # Ordinary labels keep.
    assert backup_label_or_none("Alice Smith") == "Alice Smith"
    assert backup_label_or_none("password manager notes") == \
        "password manager notes"
    assert backup_label_or_none("token count 5") == "token count 5"
    assert backup_label_or_none("modern • calm") == "modern • calm"


def test_member_plan_ancestor_collision():
    assert member_plan_or_none(
        [("a", False), ("a/b.txt", False)]) is None
    assert member_plan_or_none(
        [("a/b.txt", False), ("a", False)]) is None
    assert member_plan_or_none(
        [("a.txt", False), ("a.txt/", True)]) is None
    # An explicit directory ancestor is legitimate.
    assert member_plan_or_none(
        [("a/", True), ("a/b.txt", False)]) == ["a", "a/b.txt"]
    assert member_plan_or_none(
        [("a/b.txt", False), ("a/", True)]) == ["a/b.txt", "a"]


def test_extract_ancestor_collision_refused_before_write(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("a", "x")
        archive.writestr("a/b.txt", "y")
    buf.seek(0)
    dest = tmp_path / "zip-out"
    try:
        with zipfile.ZipFile(buf) as archive:
            wake._safe_extract_zip(archive, dest)
        raise AssertionError("ancestor collision extracted")
    except ValueError:
        pass
    assert not list(dest.rglob("*"))

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for name, data in (("a", b"x"), ("a/b.txt", b"y")):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    buf.seek(0)
    dest = tmp_path / "tar-out"
    try:
        with tarfile.open(fileobj=buf) as archive:
            wake._safe_extract_tar(archive, dest)
        raise AssertionError("ancestor collision extracted")
    except ValueError:
        pass
    assert not list(dest.rglob("*"))


def test_verify_unreadable_member_is_violation_not_crash(tmp_path):
    path = _bundle(tmp_path, [("a.txt", "hello world"),
                              ("SUMMARY.txt", "ok")])
    data = bytearray(path.read_bytes())
    data[6] |= 1  # encrypted flag, local header
    central = data.find(b"PK\x01\x02")
    data[central + 8] |= 1
    path.write_bytes(bytes(data))
    violations = verify_bundle(path)
    assert any("无法读取" in item for item in violations), violations

    path = _bundle(tmp_path, [("a.txt", "hello world"),
                              ("SUMMARY.txt", "ok")])
    data = bytearray(path.read_bytes())
    data[8] = 99  # unknown compression method
    central = data.find(b"PK\x01\x02")
    data[central + 10] = 99
    path.write_bytes(bytes(data))
    violations = verify_bundle(path)
    assert any("无法读取" in item for item in violations), violations


def test_verify_shadow_identity_and_sensitive_name(tmp_path):
    # Fullwidth manifest is the manifest: a missing SUMMARY is
    # still a violation, never a silent pass.
    path = _bundle(tmp_path, [("a.txt", "hi"),
                              ("ｍanifest.json", "{}")])
    violations = verify_bundle(path)
    assert any("缺少 SUMMARY" in item for item in violations), violations
    # Fullwidth SUMMARY is the summary, not a missing one.
    path = _bundle(tmp_path, [("ＳＵＭＭＡＲＹ.txt", "ok"),
                              ("manifest.json", "{}")])
    violations = verify_bundle(path)
    assert not any("缺少 SUMMARY" in item for item in violations), \
        violations
    # Sensitive member names judge on the normalised identity:
    # fullwidth and separator-split spellings do not evade.
    path = _bundle(tmp_path, [("ｐａｓｓｗｏｒｄ.txt", "hi"),
                              ("pass word.txt", "hi"),
                              ("api key.txt", "hi"),
                              ("SUMMARY.txt", "ok")])
    violations = verify_bundle(path)
    joined = "\n".join(violations)
    assert "password" in joined and "apikey" in joined, violations
