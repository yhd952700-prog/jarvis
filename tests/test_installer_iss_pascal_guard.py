"""Inno Setup Pascal guard: no undeclared identifiers in jarvis.iss.

Windows Installer notifications carried 107 failures whose root
class included ISCC "unknown identifier 'Full'" -- a Pascal
variable used in [Code] without a var declaration. ISCC only
runs on the Windows dispatch workflow, so the same class could
land on integration and stay red until the next manual build.
This guard parses each function/procedure in [Code] and fails
if an assignment or for-loop variable is not declared in the
parameter list, the var block, or the global var block
(Result excluded). It is a配套 hard gate, not an ISCC compile:
the real compile still runs on windows-2022.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISS = ROOT / "installer" / "jarvis.iss"


def _undeclared():
    text = ISS.read_text(encoding="utf-8")
    code = text.split("[Code]", 1)[1]
    # Line-based only: apostrophes/braces inside the long Chinese
    # comments make regex string/comment stripping merge chunks.
    lines = code.splitlines()
    starts = [(i, line) for i, line in enumerate(lines)
              if re.match(r"^(function|procedure)\s+\w+", line)]
    starts.append((len(lines), "END"))
    globals_ = set()
    pre = "\n".join(lines[:starts[0][0]])
    for m in re.finditer(r"(?m)^\s*([A-Za-z_][\w, ]*):(?!=)\s*[A-Za-z]", pre):
        for name in m.group(1).split(","):
            globals_.add(name.strip())
    bad = []
    for (i, hdr), (j, _) in zip(starts, starts[1:]):
        chunk = lines[i:j]
        body = "\n".join(chunk)
        head = body.split("\nbegin", 1)[0]
        declared = set(globals_) | {"Result"}
        pm = re.search(r"\((.*)\)", head, re.S)
        if pm:
            for part in pm.group(1).split(";"):
                for name in re.findall(r"[A-Za-z_]\w*",
                                       part.split(":")[0]):
                    if name not in ("const", "var", "out"):
                        declared.add(name)
        vm = re.search(r"(?ms)^var\s*(.*?)(?=^begin)", body)
        if vm:
            for m in re.finditer(r"(?m)^\s*([A-Za-z_][\w, ]*):(?!=)",
                                 vm.group(1)):
                for name in m.group(1).split(","):
                    declared.add(name.strip())
        for m in re.finditer(r"(?m)^\s*([A-Za-z_]\w*)\s*:=", body):
            if m.group(1) not in declared:
                bad.append((hdr.strip(), m.group(1)))
        for m in re.finditer(r"\bfor\s+([A-Za-z_]\w*)\s*:=", body):
            if m.group(1) not in declared:
                bad.append((hdr.strip(), m.group(1)))
    return bad


def test_iss_pascal_no_undeclared_identifiers():
    assert _undeclared() == []


def test_iss_full_variable_declared_where_used():
    # The historical ISCC red named 'Full' specifically: every
    # function using it must declare it in its var block.
    text = ISS.read_text(encoding="utf-8")
    code = text.split("[Code]", 1)[1]
    lines = code.splitlines()
    starts = [(i, line) for i, line in enumerate(lines)
              if re.match(r"^(function|procedure)\s+\w+", line)]
    starts.append((len(lines), "END"))
    users = 0
    for (i, hdr), (j, _) in zip(starts, starts[1:]):
        body = "\n".join(lines[i:j])
        if not re.search(r"\bFull\b", body):
            continue
        users += 1
        head = body.split("\nbegin", 1)[0]
        assert re.search(r"\bFull\s*[,;:]", head), hdr
    assert users >= 1
