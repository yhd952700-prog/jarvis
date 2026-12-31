"""A27: line reading must be bounded (no bare readline/readlines).

A16-A22 capped whole reads, A23-A26 capped waits, but line-shaped
reads stayed bare: skill audit ``readlines()`` swallowed whole daily
files before filtering to ``limit`` rows, the gateway log pump's
``readline()`` accumulated one newline-free giant line whole before
redacting it, and the retention anchor held file + line list +
records at once.  Every shipped line read now carries a size cap;
overlong lines are truncated/discarded, never accumulated.
"""
import ast
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _bare_line_reads():
    bad = []
    for base in ("src", "scripts", "plugins"):
        root = ROOT / base
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.py")):
            if "dual_engine" in path.parts:
                continue
            tree = ast.parse(
                path.read_text(encoding="utf-8", errors="replace"))
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)):
                    continue
                if node.func.attr == "readlines":
                    bad.append(f"{path.relative_to(ROOT)}:{node.lineno}")
                elif node.func.attr == "readline" and not node.args:
                    bad.append(f"{path.relative_to(ROOT)}:{node.lineno}")
    return bad


def test_no_bare_line_reads_in_shipped_python():
    bad = _bare_line_reads()
    assert not bad, f"unbounded line reads: {bad}"


def _extract_function(relpath, name, extra_globals):
    tree = ast.parse((ROOT / relpath).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            code = compile(ast.Module(body=[node], type_ignores=[]),
                           relpath, "exec")
            namespace = dict(extra_globals)
            exec(code, namespace)  # noqa: S102 - own source, test only
            return namespace[name]
    raise AssertionError(f"{name} not found in {relpath}")


def test_iter_audit_lines_discards_overlong_line():
    iter_lines = _extract_function(
        "src/gateway/skill_runtime.py", "iter_audit_lines",
        {"_AUDIT_LINE_CAP": 16})
    handle = io.StringIO("ok1\n" + "x" * 100 + "\nok2\nlast-no-newline")
    assert list(iter_lines(handle)) == [
        "ok1\n", None, "ok2\n", "last-no-newline"]


def test_gateway_log_pump_truncates_giant_line():
    tree = ast.parse(
        (ROOT / "src/desktop/service.py").read_text(encoding="utf-8"))
    pump = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_pump":
            pump = node
            break
    assert pump is not None
    pump.decorator_list = []
    code = compile(ast.Module(body=[pump], type_ignores=[]),
                   "service.py", "exec")
    namespace = {"Any": object, "contextlib": __import__("contextlib")}
    exec(code, namespace)  # noqa: S102 - own source, test only

    class FakeCapture:
        def __init__(self):
            self.written = []

        def write(self, raw):
            self.written.append(raw)

    capture = FakeCapture()
    giant = b"a" * (2 * 1024 * 1024) + b"\nshort\n"
    namespace["_pump"](capture, io.BytesIO(giant))
    assert len(capture.written) == 2
    assert capture.written[0].endswith(b" [line truncated]\n")
    assert len(capture.written[0]) < 1024 * 1024
    assert capture.written[1] == b"short\n"
