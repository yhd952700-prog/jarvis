"""wiring116: bib/ris/ipynb hand parsers replaced by mature OSS.

bibtexparser (MIT), rispy (MIT), nbformat (BSD-3-Clause) are the
single parsing authority per face; the hand-rolled regex/JSON
counters are deleted, not kept as fallback.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

def _assert_no_hand_regex(src):
    """No hand regex: AST-level, not substring.

    Substring ``"import re" not in src`` false-positived on
    ``from src.common.atomic_write import read_bounded_bytes``
    (CI 52964883168 head cluster, 15 faces) after the bounded-read
    sweep, while missing ``import re as regex`` /
    ``from re import findall``. Parse and check imports + calls.
    """
    import ast

    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name != "re" and not a.name.startswith("re.")
                       for a in node.names), "import re"
        elif isinstance(node, ast.ImportFrom):
            assert node.module != "re", "from re import ..."
        elif isinstance(node, ast.Attribute):
            assert not (isinstance(node.value, ast.Name)
                        and node.value.id == "re"
                        and node.attr in ("findall", "compile", "search",
                                          "match", "sub", "split")), \
                f"re.{node.attr}"
        elif isinstance(node, ast.Call):
            assert not (isinstance(node.func, ast.Name)
                        and node.func.id == "__import__"
                        and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and node.args[0].value == "re"), "__import__('re')"



def test_three_faces_use_mature_parser_no_hand_regex():
    bib = (ROOT / "src/documents/bib_job.py").read_text(encoding="utf-8")
    ris = (ROOT / "src/documents/ris_job.py").read_text(encoding="utf-8")
    ipynb = (ROOT / "src/documents/ipynb_job.py").read_text(encoding="utf-8")
    assert "import bibtexparser" in bib and "parse_string" in bib
    assert "import rispy" in ris and "rispy.loads" in ris
    assert "import nbformat" in ipynb and "nbformat.reads" in ipynb
    for src in (bib, ris):
        _assert_no_hand_regex(src)
    assert "json.loads" not in ipynb


def test_deps_declared_in_pyproject():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"bibtexparser>=', '"rispy>=', '"nbformat>='):
        assert dep in text, dep


def test_wiring118_faces_use_mature_parser():
    patch = (ROOT / "src/documents/patch_job.py").read_text(encoding="utf-8")
    hosts = (ROOT / "src/documents/hosts_job.py").read_text(encoding="utf-8")
    tex = (ROOT / "src/documents/tex_job.py").read_text(encoding="utf-8")
    assert "from unidiff import PatchSet" in patch
    assert "from python_hosts import Hosts" in hosts
    assert "LatexWalker" in tex
    for src in (patch, tex):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"unidiff>=', '"python-hosts>=', '"pylatexenc>='):
        assert dep in text, dep


def test_wiring119_faces_use_mature_parser():
    cron = (ROOT / "src/documents/cron_job.py").read_text(encoding="utf-8")
    org = (ROOT / "src/documents/org_job.py").read_text(encoding="utf-8")
    mw = (ROOT / "src/documents/mediawiki_job.py").read_text(encoding="utf-8")
    assert "from croniter import croniter" in cron and "croniter.is_valid" in cron
    assert "import orgparse" in org and "orgparse.loads" in org
    assert "import mwparserfromhell" in mw and "mwparserfromhell.parse" in mw
    for src in (cron, org, mw):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"croniter>=', '"orgparse>=', '"mwparserfromhell>='):
        assert dep in text, dep


def test_wiring123_faces_use_mature_parser():
    textile = (ROOT / "src/documents/textile_job.py").read_text(encoding="utf-8")
    fountain = (ROOT / "src/documents/fountain_job.py").read_text(encoding="utf-8")
    assert "import textile" in textile and "textile.textile" in textile
    assert "from fountain_parser import" in fountain and "parse(" in fountain
    for src in (textile, fountain):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"textile>=', '"fountain-parser>='):
        assert dep in text, dep


def test_wiring124_faces_use_mature_parser():
    ged = (ROOT / "src/documents/ged_job.py").read_text(encoding="utf-8")
    service = (ROOT / "src/documents/service_job.py").read_text(encoding="utf-8")
    assert "from gedcom7 import" in ged and "loads(" in ged
    assert "import configparser" in service and "RawConfigParser" in service
    for src in (ged, service):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"gedcom7>=' in text


def test_wiring125_faces_use_mature_parser():
    gltf = (ROOT / "src/documents/gltf_job.py").read_text(encoding="utf-8")
    stl = (ROOT / "src/documents/stl_job.py").read_text(encoding="utf-8")
    assert "from pygltflib import GLTF2" in gltf and "GLTF2.from_json" in gltf
    assert "json.loads" not in gltf
    assert "from stl import" in stl and "Mesh.from_file" in stl
    assert "import struct" not in stl and "splitlines" not in stl
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"pygltflib>=', '"numpy-stl>='):
        assert dep in text, dep


def test_wiring126_faces_use_mature_parser():
    rst = (ROOT / "src/documents/rst_job.py").read_text(encoding="utf-8")
    nbib = (ROOT / "src/documents/nbib_job.py").read_text(encoding="utf-8")
    assert "publish_doctree" in rst
    assert "from Bio import Medline" in nbib and "Medline.parse" in nbib
    for src in (rst, nbib):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    for dep in ('"docutils>=', '"biopython>='):
        assert dep in text, dep


def test_wiring127_faces_use_mature_parser():
    torrent = (ROOT / "src/documents/torrent_job.py").read_text(encoding="utf-8")
    bookmarks = (ROOT / "src/documents/bookmarks_job.py").read_text(encoding="utf-8")
    assert "from torrent_parser import" in torrent and "TorrentFileParser" in torrent
    assert "def _decode" not in torrent
    assert "lxml" in bookmarks and "fromstring" in bookmarks
    assert "HTMLParser" not in bookmarks
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"torrent-parser>=' in text


def test_wiring128_faces_use_mature_parser():
    gem = (ROOT / "src/documents/gemtext_job.py").read_text(encoding="utf-8")
    assert "from gemtext import" in gem and "Gemtext(" in gem
    assert "in_pre" not in gem and "startswith" not in gem
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"gemtext>=' in text


def test_wiring129_faces_use_mature_parser():
    typst = (ROOT / "src/documents/typst_job.py").read_text(encoding="utf-8")
    reg = (ROOT / "src/documents/reg_job.py").read_text(encoding="utf-8")
    assert "tokenize_code" in typst and '"typst"' in typst
    assert "tokenize_code" in reg and '"registry"' in reg
    for src in (typst, reg):
        _assert_no_hand_regex(src)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"pygments>=' in text


def test_wiring131_faces_use_mature_parser():
    creole = (ROOT / "src/documents/creole_job.py").read_text(encoding="utf-8")
    assert "from creoleparser import text2html" in creole
    _assert_no_hand_regex(creole)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"creoleparser>=' in text


def test_wiring133_faces_use_mature_parser():
    adoc = (ROOT / "src/documents/adoc_job.py").read_text(encoding="utf-8")
    assert "from all2md import to_ast" in adoc
    _assert_no_hand_regex(adoc)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"all2md>=' in text


def test_wiring134_faces_use_mature_parser():
    obj = (ROOT / "src/documents/obj_job.py").read_text(encoding="utf-8")
    assert "from tinyobjloader import loads" in obj
    _assert_no_hand_regex(obj)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"tinyobjloader>=' in text


def test_wiring137_faces_use_mature_parser():
    enw = (ROOT / "src/documents/enw_job.py").read_text(encoding="utf-8")
    assert "from bibliography_io.loaders.enl import load_enl" in enw
    _assert_no_hand_regex(enw)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"bibliography-io>=' in text


def test_wiring138_faces_use_mature_parser():
    ciw = (ROOT / "src/documents/ciw_job.py").read_text(encoding="utf-8")
    assert "from bibliography_io.loaders.enl import load_enl" in ciw
    _assert_no_hand_regex(ciw)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"bibliography-io>=' in text


def test_wiring139_faces_use_mature_parser():
    step = (ROOT / "src/documents/step_job.py").read_text(encoding="utf-8")
    assert "from pygments_step import StepFileLexer" in step
    _assert_no_hand_regex(step)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"pygments-step>=' in text


def test_wiring140_faces_use_mature_parser():
    dxf = (ROOT / "src/documents/dxf_job.py").read_text(encoding="utf-8")
    assert "from ezdxf.lldxf.tags import text2tags" in dxf
    assert "splitlines" not in dxf
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"ezdxf>=' in text


def test_wiring141_faces_use_mature_parser():
    pod = (ROOT / "src/documents/pod_job.py").read_text(encoding="utf-8")
    assert "import tree_sitter_pod" in pod
    _assert_no_hand_regex(pod)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"tree-sitter-pod>=' in text


def test_wiring142_faces_use_mature_parser():
    geo = (ROOT / "src/documents/geojson_job.py").read_text(encoding="utf-8")
    assert "from geojson import" in geo and "loads(" in geo
    assert "loads_json" not in geo
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"geojson>=' in text


def test_wiring143_faces_use_mature_parser():
    svg = (ROOT / "src/documents/svg_job.py").read_text(encoding="utf-8")
    assert "from svgelements import" in svg and "SVG.parse" in svg
    assert "SHAPES" not in svg
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"svgelements>=' in text


def test_wiring144_faces_use_mature_parser():
    log = (ROOT / "src/documents/log_job.py").read_text(encoding="utf-8")
    assert "from pygrok import Grok" in log and "TIMESTAMP_ISO8601" in log
    _assert_no_hand_regex(log)
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '"pygrok>=' in text
