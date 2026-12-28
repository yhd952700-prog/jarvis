"""sbom-check-d guards: shadow identity / evil keys / descriptive
secret riding (20261227)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from common.sbom_value import (  # noqa: E402
    judged_lockfile, judged_sbom, judged_sbom_text,
    judged_vuln_report)

HASH = "a" * 64
SECRET = "sk-" + "a" * 36


def _comp(name="requests", version="2.32.0", **kw):
    comp = {"name": name, "version": version,
            "licenses": [{"license": {"id": "MIT"}}]}
    comp.update(kw)
    return comp


def _sbom(*comps):
    return {"bomFormat": "CycloneDX", "specVersion": "1.5",
            "components": list(comps)}


def test_shadow_identity_duplicates_and_vocab():
    # Fullwidth / Cyrillic-homoglyph spellings are the same
    # component and bom-ref, not shadow rows beside the judged one.
    assert not judged_sbom(_sbom(
        _comp(), _comp("ｒｅｑｕｅｓｔｓ")))["ok"]
    assert judged_sbom(_sbom(
        _comp(), _comp("ｒｅｑｕｅｓｔｓ")))["duplicates"]
    assert judged_sbom(_sbom(
        _comp(), _comp("rеquests")))["duplicates"]
    assert judged_sbom(_sbom(
        _comp(**{"bom-ref": "ref-1"}),
        _comp("other", **{"bom-ref": "ｒｅｆ-1"})))["duplicates"]
    # Shadow spellings of judged vocabulary read their true value:
    # fullwidth type/scope/license expression still judge.
    assert judged_sbom(_sbom(_comp(
        type="ｌｉｂｒａｒｙ", scope="ｒｅｑｕｉｒｅｄ",
        licenses=[{"expression": "ＭＩＴ"}])))["ok"]
    # Legitimate accented / CJK names keep passing.
    assert judged_sbom(_sbom(_comp("café-lib")))["ok"]
    assert judged_sbom(_sbom(_comp("中文组件")))["ok"]


def test_combining_split_secret_and_no_substance():
    split = "sk-́" + "a" * 36
    assert judged_sbom_text(split) is None
    assert not judged_sbom(_sbom(_comp(split)))["ok"]
    assert judged_sbom_text("!!!") is None
    assert not judged_sbom(_sbom(_comp("!!!")))["ok"]
    # Lockfile findings never present the split secret as a name.
    result = judged_lockfile(f"{split}==1.0 --hash=sha256:{HASH}\n")
    assert result["unpinned"] == ["unknown"]
    assert judged_sbom_text("café") == "café"


def test_evil_and_canonical_duplicate_keys():
    class Evil(str):
        def __eq__(self, other):
            raise RuntimeError("evil eq")

        def __hash__(self):
            return hash("name")

    evil = {Evil("name"): "requests", "version": "2.32.0",
            "licenses": [{"license": {"id": "MIT"}}]}
    assert not judged_sbom(_sbom(evil))["ok"]
    # A fullwidth shadow key beside the judged key is one key
    # read twice, never a second reading.
    shadow = _comp()
    shadow["ｎａｍｅ"] = "other"
    assert not judged_sbom(_sbom(shadow))["ok"]
    report = {"results": [{"packages": [{
        "package": {"name": "requests", "version": "2.32.0"},
        "vulnerabilities": [{Evil("id"): "CVE-1",
                             "severity": "low"}]}]}]}
    # Evil key hashes as "id" only via its hook; must not crash.
    assert judged_vuln_report(report, source="osv")["gate"] == "fail"


def test_descriptive_fields_judge_present_secret():
    for kw in ({"group": SECRET},
               {"description": f"see {SECRET}"},
               {"copyright": SECRET},
               {"externalReferences": [{
                   "type": "website",
                   "url": f"https://x.example/{SECRET}"}]},
               {"properties": [{"name": "k", "value": SECRET}]},
               {"properties": [{"name": "k", "value": "x" * 5000}]},
               {"externalReferences": "garbage"},
               {"properties": [{"name": "k"}]}):
        assert not judged_sbom(_sbom(_comp(**kw)))["ok"], kw
    # Same-alg variant hashes (node win-x64/arm64 in the real
    # SBOM) and empty property values are legitimate.
    assert judged_sbom(_sbom(_comp(
        properties=[{"name": "flag", "value": ""}],
        hashes=[{"alg": "SHA-256", "content": HASH},
                {"alg": "SHA-256", "content": "b" * 64}])))["ok"]
    # Real descriptive fields still pass.
    assert judged_sbom(_sbom(_comp(
        description="HTTP library", group="org.example",
        externalReferences=[{"type": "website",
                             "url": "https://example.org"}],
        properties=[{"name": "k", "value": "v" * 700}],
        hashes=[{"alg": "SHA-256", "content": HASH},
                {"alg": "SHA-256", "content": HASH}])))["ok"]


def test_vuln_shadow_spellings_judge_true_value():
    report = {"results": [{"packages": [{
        "package": {"name": "requests", "version": "2.32.0",
                    "ecosystem": "ＰｙＰＩ"},
        "vulnerabilities": [
            {"id": "CVE-2024-1", "severity": "ｃｒｉｔｉｃａｌ"},
            {"id": "ＣＶＥ-2024-1", "severity": "low",
             "aliases": ["ＧＨＳＡ-aaaa"]},
        ]}]}]}
    result = judged_vuln_report(report, source="osv")
    assert result["gate"] == "fail"
    assert result["counts"]["critical"] == 1
    assert result["total"] == 1
    # Shadow package spelling merges with the judged package row:
    # a low repeat cannot mask the critical one.
    report["results"][0]["packages"].append({
        "package": {"name": "ｒｅｑｕｅｓｔｓ",
                    "version": "2.32.0"},
        "vulnerabilities": [{"id": "CVE-2024-1",
                             "severity": "low"}]})
    result = judged_vuln_report(report, source="osv")
    assert result["total"] == 1
    assert result["counts"]["critical"] == 1
