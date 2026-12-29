"""Cold-start knife 4 guards (2026-12-29 line3).

Importing a dual_engine judgement submodule (dragged into gateway
startup via src.common.bool_value) must not eagerly import the package
root's supervisor chain or jsonschema: protocol top-level jsonschema
plus eager root supervisor, cumulative ~2.75s importtime at load ~9,
for machinery startup never touches. (client/protocol/computer still
load via judgement inheritance, honestly not claimed.) Root names
must still resolve lazily and validate() must still really validate.
"""
import subprocess
import sys


def _run(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True, text=True, timeout=120)


def test_judgement_import_does_not_drag_sidecar_chain():
    proc = _run(
        "import sys\n"
        "import src.dual_engine.bool_value_judgement\n"
        "for heavy in ('src.dual_engine.supervisor', 'jsonschema',\n"
        "              'jsonschema_specifications'):\n"
        "    assert heavy not in sys.modules, heavy\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_root_names_still_resolve_lazily():
    proc = _run(
        "import sys\n"
        "from src.dual_engine import SidecarClient, PROTOCOL_VERSION\n"
        "assert SidecarClient is not None and PROTOCOL_VERSION\n"
        "assert 'src.dual_engine.client' in sys.modules\n"
        "import src.dual_engine as de\n"
        "assert 'SidecarSupervisor' in dir(de)\n"
        "try:\n"
        "    de.NoSuchName\n"
        "    raise AssertionError('must raise AttributeError')\n"
        "except AttributeError:\n"
        "    pass\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]


def test_validate_still_really_validates():
    proc = _run(
        "from src.dual_engine.protocol import validate, SidecarError\n"
        "validate({'type': 'object', 'properties': {'a': {'type': 'integer'}},"
        " 'additionalProperties': False}, {'a': 1})\n"
        "for bad in ({'a': 1.0}, {'a': True}, {'b': 1}):\n"
        "    try:\n"
        "        validate({'type': 'object', 'properties':"
        " {'a': {'type': 'integer'}}, 'additionalProperties': False}, bad)\n"
        "        raise AssertionError(bad)\n"
        "    except SidecarError:\n"
        "        pass\n"
        "print('ok')\n")
    assert proc.returncode == 0, proc.stderr[-2000:]
