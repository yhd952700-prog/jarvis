"""notice-check-d 20261227: declaration residual judging fail-closed."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


tpn = _load("tpn_d", "packaging/third_party_notices.py")
nv = _load("notice_value_d", "src/common/notice_value.py")


def _mk(sp, dirname, meta):
    d = sp / dirname
    d.mkdir(parents=True)
    (d / "METADATA").write_text(meta, encoding="utf-8")
    (d / "licenses").mkdir()
    (d / "licenses" / "LICENSE.txt").write_text(
        "MIT text " * 20, encoding="utf-8")
    return d


def test_name_regex_and_invisible_identity():
    for bad in ("a/../../etc", "a:b", "a;b", "a[b]", "a\\b", "a..",
                "a-", "a_", "a.", "a/b", "a%20b", "a\u034f",
                "a\ufe0f", "a\u00a0b"):
        assert nv.judged_name(bad) is None, bad
    assert nv.judged_name("good-pkg") == "good-pkg"
    assert nv.judged_name("a") == "a"
    assert nv.judged_license("MIT\u034f") is None
    assert nv.judged_license("{{RESTRICTIVE_STATEMENT}}") is None
    assert nv.judged_license("[click](https://evil.example)") is None


def test_unknown_and_term_not_masked_by_permissive():
    for lic in ("MIT AND SomeCustomLicense", "MIT AND LicenseRef-Foo",
                "Apache-2.0 AND SomeCustom", "MIT AND Commons-Clause",
                "MIT AND Hippocratic-2.1", "MIT AND EPL-2.0",
                "MIT, SomeCustom", "MIT WITH Unknown-Exception"):
        assert nv.restrictive_license(lic) is True, lic
    for lic in ("MIT", "MIT AND PSF-2.0", "MIT AND MPL-2.0",
                "BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0",
                "MPL-2.0 AND (Apache-2.0 OR MIT)",
                "MIT AND (GPL-3.0 OR Apache-2.0)",
                "(MIT AND GPL-3.0) OR Apache-2.0",
                "MIT WITH Classpath-exception-2.0",
                "GPL-3.0-or-later OR Apache-2.0"):
        assert nv.restrictive_license(lic) is False, lic
    assert nv.restrictive_license("GPL-2.0 WITH Classpath-exception-2.0")
    assert nv.restrictive_license("MIT AND (GPL-3.0") is True
    assert nv.restrictive_license("MIT AND") is True


def test_home_garbage_port_and_host_labels():
    for bad in ("https://example.com:99999/x", "https://example.com:0/x",
                "https://example.com:abc/x", "https://example..com/x",
                "https://-example.com/x", "https://example-.com/x",
                "https://_example.com/x", "https://example.com\u00a0/x",
                "https://example.com/x\u034f"):
        assert nv.judged_home(bad) == "", bad

    class Evil:
        def __eq__(self, other):
            raise AssertionError("evil eq ran")

    assert nv.judged_home(Evil()) == ""
    assert nv.judged_home("https://example.com/x") == \
        "https://example.com/x"
    assert nv.judged_home("https://[::1]/x") == "https://[::1]/x"
    assert nv.judged_home("https://127.0.0.1:8443/x")


def test_pins_unjudgeable_lines_not_skipped():
    for bad in ("-r other.txt\na==1.0\n", "a @ https://e.example/a.whl\n",
                "a~=1.0\n", "a/b==1.0\n", "a[evil/extra]==1.0\n",
                "--index-url https://evil.example\na==1.0\n"):
        with pytest.raises(ValueError):
            nv.judged_pins(bad)
    pins = nv.judged_pins(
        "a==1.0 # comment\n"
        "b[extra]==2.0 \\\n    --hash=sha256:" + "a" * 64 + "\n")
    assert pins == {"a": "1.0", "b": "2.0"}


def test_header_case_and_copyright_do_not_mask(tmp_path):
    sp = tmp_path / "sp"
    sp.mkdir()
    _mk(sp, "a-1.0.dist-info",
        "Name: a\nVersion: 1.0\nLicense-Expression: MIT\n"
        "license-expression: GPL-3.0\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp)
    sp2 = tmp_path / "sp2"
    sp2.mkdir()
    _mk(sp2, "b-1.0.dist-info",
        "Name: b\nVersion: 1.0\n"
        "License: Copyright 2024, licensed under GPL-3.0 terms\n"
        "Classifier: License :: OSI Approved :: MIT License\n")
    _mk(sp2, "c-1.0.dist-info",
        "Name: c\nVersion: 1.0\nLicense-Expression: MIT\n"
        "classifier: License :: OSI Approved :: "
        "GNU General Public License v3 (GPLv3)\n")
    _mk(sp2, "e-1.0.dist-info",
        "Name: e\nVersion: 1.0\n"
        "License: Copyright 2024 Example Inc. All rights reserved.\n"
        "Classifier: License :: OSI Approved :: MIT License\n")
    items = tpn.collect(sp2)
    hits = tpn._restrictive_hits(items)
    assert len(hits) == 2, hits
    sp3 = tmp_path / "sp3"
    sp3.mkdir()
    _mk(sp3, "d-1.0.dist-info",
        "Name: d\nVersion: 1.0\n"
        "License-Expression: {{RESTRICTIVE_STATEMENT}}\n")
    with pytest.raises(SystemExit):
        tpn.collect(sp3)
