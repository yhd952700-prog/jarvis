"""sbom-check-c guards: residual exact/secret/consistency shapes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.sbom_value import (  # noqa: E402
    judged_lockfile, judged_sbom, judged_sbom_text,
    judged_vuln_report)

HASH = "a" * 64
SECRET = "sk-" + "a" * 40


def _comp(**kw):
    comp = {"name": "pkg", "version": "1.0", "type": "library",
            "licenses": [{"license": {"id": "MIT"}}]}
    comp.update(kw)
    return comp


def _sbom(*comps):
    return judged_sbom({"bomFormat": "CycloneDX",
                        "specVersion": "1.5",
                        "components": list(comps)})


def test_space_split_secret_never_rides_text_or_findings():
    assert judged_sbom_text("sk- " + "a" * 40) is None
    assert judged_sbom_text("sk -" + "a" * 40) is None
    assert not _sbom(_comp(name="sk- " + "a" * 40))["ok"]
    report = judged_vuln_report(
        {"results": [{"packages": [{
            "package": {"name": "pkg"},
            "vulnerabilities": [{
                "id": "sk- " + "a" * 40, "severity": "low"}]}]}]},
        source="osv")
    assert report["gate"] == "fail"
    assert SECRET not in str(report)


def test_present_component_identity_fields_are_judged():
    assert _sbom(_comp(
        **{"bom-ref": "pkg:pypi/pkg@1.0",
           "purl": "pkg:pypi/pkg@1.0",
           "hashes": [{"alg": "SHA-256", "content": HASH}],
           "scope": "required",
           "supplier": {"name": "Example Org"}}))["ok"]
    for bad in (
            _comp(type="banana"),
            _comp(scope="banana"),
            _comp(purl="not a purl"),
            _comp(purl="https://evil.example/pkg"),
            _comp(**{"bom-ref": "sk- " + "a" * 40}),
            _comp(hashes=[{"alg": "MD5", "content": "garbage"}]),
            _comp(hashes=[{"alg": "SHA-256", "content": "zz"}]),
            _comp(hashes="garbage"),
            _comp(supplier={"name": SECRET}),
            _comp(supplier="garbage"),
            _comp(name="../../etc/passwd"),
            _comp(name="https://evil.example/pkg")):
        assert not _sbom(bad)["ok"], bad
    dup = _sbom(_comp(name="a", **{"bom-ref": "x"}),
                _comp(name="b", **{"bom-ref": "x"}))
    assert not dup["ok"] and dup["duplicates"]


def test_expression_with_unknown_exception_is_not_a_grant():
    assert _sbom(_comp(licenses=[{
        "expression": "GPL-2.0-only WITH "
                      "Classpath-exception-2.0"}]))["ok"]
    assert not _sbom(_comp(licenses=[{
        "expression": "MIT WITH BananaException"}]))["ok"]


def test_lockfile_extras_shadow_duplicate():
    good = f"pkg[extra]==1.0 --hash=sha256:{HASH}\n"
    assert judged_lockfile(good)["ok"]
    shadow = (f"pkg[My_Extra,my-extra]==1.0 "
              f"--hash=sha256:{HASH}\n")
    assert not judged_lockfile(shadow)["ok"]


def _vuln(vuln):
    return judged_vuln_report(
        {"results": [{"packages": [{
            "package": {"name": "pkg", "version": "1.0",
                        "ecosystem": "PyPI"},
            "vulnerabilities": [vuln]}]}]}, source="osv")


def test_vuln_severity_type_id_and_alias_shapes():
    assert _vuln({"id": "CVE-2026-1", "severity": [
        {"type": "CVSS_V3", "score": "1.0"}]})["gate"] == "pass"
    # A garbage severity type cannot mint a low score.
    bad_type = _vuln({"id": "CVE-2026-1", "severity": [
        {"type": "BANANA", "score": "1.0"}]})
    assert bad_type["gate"] == "fail"
    assert bad_type["counts"]["unknown"] == 1
    # CVSS 0.0 is a judged none, not unjudged.
    zero = _vuln({"id": "CVE-2026-1", "severity": [
        {"type": "CVSS_V3", "score": "0.0"}]})
    assert zero["gate"] == "pass"
    assert zero["counts"]["unknown"] == 0
    # Garbage ids / aliases are unparseable, never findings.
    assert _vuln({"id": "banana!!",
                  "severity": "low"})["gate"] == "fail"
    assert _vuln({"id": "CVE-2026-1", "severity": "low",
                  "aliases": [SECRET]})["gate"] == "fail"
    assert _vuln({"id": "CVE-2026-1", "severity": "low",
                  "aliases": "CVE-2026-2"})["gate"] == "fail"
    assert _vuln({"id": "GHSA-abcd-1234-efgh",
                  "severity": "low",
                  "aliases": ["CVE-2026-1"]})["gate"] == "pass"
