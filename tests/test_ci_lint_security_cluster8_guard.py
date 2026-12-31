"""Lint/security cluster8 guard: untrusted XML parsing in plugins/.

src/common/xml_parse.parse_xml is the sole hardened XML authority
(lxml, DOCTYPE/entities rejected, no network) since 2026-12-19, but
its writ stopped at src/: plugins/excel (xlsx parts), plugins/rss
(fetched feed + OPML) and plugins/xml (user XML + XSLT) still parsed
untrusted input with raw ElementTree.fromstring, whose internal
entity expansion is unbounded (billion-laughs probe expanded a
~300-byte payload to 3000 chars; deeper nesting scales freely), and
the XSLT path used lxml's default parser with no access control.
Pin plugins/ to the authority: no ET/etree/minidom fromstring or
parseString anywhere under plugins/, and the XSLT transform must
carry an explicit access control denying file/network access.
Building new documents with ElementTree (Element/SubElement/
tostring) stays legal.
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UNSAFE = {"fromstring", "parseString"}


def _violations() -> list[str]:
    found = []
    for path in sorted((ROOT / "plugins").rglob("*.py")):
        try:
            module = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue  # compile/flake gates own syntax errors
        for node in ast.walk(module):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr in UNSAFE:
                found.append(
                    f"{path.relative_to(ROOT)}:{node.lineno} .{func.attr}()"
                )
    return found


def test_plugins_parse_untrusted_xml_only_via_authority():
    violations = _violations()
    assert violations == [], (
        "raw XML parsing in plugins/ bypasses src.common.xml_parse "
        f"hardened authority: {violations}"
    )
    for rel in (
        "plugins/excel/excel_plugin.py",
        "plugins/rss/rss_plugin.py",
        "plugins/xml/xml_plugin.py",
    ):
        source = (ROOT / rel).read_text(encoding="utf-8")
        assert "from src.common.xml_parse import" in source, rel
        assert "parse_xml(" in source, rel


def test_xslt_transform_denies_file_and_network():
    source = (ROOT / "plugins/xml/xml_plugin.py").read_text(encoding="utf-8")
    assert "XSLTAccessControl" in source
    for flag in ("read_file=False", "write_file=False",
                 "read_network=False", "write_network=False"):
        assert flag in source, flag
