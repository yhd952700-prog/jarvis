"""Batch 24 POC: deno + ortools runtime/solver faces.

Division ruling (no second authority on either face):
Deno 2.9.10 (MIT, upstream LICENSE.md verbatim Copyright
2018-2026 the Deno authors; linux x64 zip 43,006,120 bytes,
sha256 8ce63c0f...cb2b63 pinned in tools-verify) is proven
whole here -- TypeScript run with explicit permission flags,
permission-denied fail-closed, deno check -- but Node
24.24.0 (.nvmrc pin, shipped sidecar/frontend toolchain)
stays the sole JS/TS runtime authority: deno is a pinned
preset only, not bundled/installed/redistributed, no second
runtime authority (queue class 3 duplicate loser, proven not
promoted). OR-Tools 9.15.6755 (Apache-2.0, upstream LICENSE
verbatim; PyPI wheel hash-pinned closure in
packaging/ci-runtime-solver-poc-requirements.txt) is proven
whole -- CP-SAT integer model + GLOP linear solver cross-
check on one fixture -- as a pinned preset only: not a
runtime dependency, not bundled (wheel ~30MB plus
pandas/numpy/protobuf), no solver authority is created in
src (zero ortools import), wiring a solver face needs a
QG/Hughes ruling. Both single exits (deno_status /
ortools_status, entries deno-check / ortools-check) stay
status-only behind approval. The deno brute-force optimum,
the node (authority runtime) optimum and the CP-SAT optimum
must agree. Real user code/data runs stay NOT_VERIFIED.
Exit 0 only if both really run as asserted.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.common.deno_status import deno_status  # noqa: E402
from src.common.ortools_status import ortools_status  # noqa: E402

DENO_SHA256 = ("8ce63c0f2940d01c56d01c24669876398f2308ace98791"
               "f0648e882e09cb2b63")

FIXTURE_TS = """
type Item = { w: number; v: number };
const items: Item[] = JSON.parse(
  await Deno.readTextFile(Deno.args[0]));
let best = 0;
for (let x = 0; x <= 10; x++) {
  for (let y = 0; y <= 10; y++) {
    if (items[0].w * x + items[1].w * y <= 10) {
      best = Math.max(best, items[0].v * x + items[1].v * y);
    }
  }
}
console.log("deno optimum=" + best + " items=" + items.length);
"""

FIXTURE_JS = """
const fs = require("fs");
const items = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let best = 0;
for (let x = 0; x <= 10; x++) {
  for (let y = 0; y <= 10; y++) {
    if (items[0].w * x + items[1].w * y <= 10) {
      best = Math.max(best, items[0].v * x + items[1].v * y);
    }
  }
}
console.log("node optimum=" + best + " items=" + items.length);
"""


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True,
                          timeout=300, **kw)


def main() -> int:
    deno = deno_status()
    assert deno["provider"] == "deno"
    assert deno["licence"] == "MIT"
    assert deno["pinned_version"] == "2.9.10"
    assert deno["runs_code"] is False
    assert deno["approval_required"] is True
    assert (ROOT / ".nvmrc").read_text().strip() == "24.24.0"

    ort = ortools_status()
    assert ort["provider"] == "ortools"
    assert ort["licence"] == "Apache-2.0"
    assert ort["pinned_version"] == "9.15.6755"
    assert ort["bundled"] is False
    assert ort["runs_solver"] is False
    assert ort["approval_required"] is True

    deno_bin = os.environ.get("DENO_BIN") or shutil.which("deno")
    assert deno_bin, "DENO_BIN/deno not found (tools-verify pins it)"
    ver = run([deno_bin, "--version"])
    print(ver.stdout)
    assert ver.returncode == 0 and "deno 2.9.10" in ver.stdout

    items = [{"w": 2, "v": 3}, {"w": 1, "v": 2}]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        data = tmp / "items.json"
        data.write_text(json.dumps(items), encoding="utf-8")
        ts = tmp / "main.ts"
        ts.write_text(FIXTURE_TS, encoding="utf-8")
        chk = run([deno_bin, "check", str(ts)])
        assert chk.returncode == 0, chk.stderr[-1000:]
        ok = run([deno_bin, "run", f"--allow-read={tmp}",
                  str(ts), str(data)])
        print(ok.stdout)
        assert ok.returncode == 0, ok.stderr[-1000:]
        assert "deno optimum=20 items=2" in ok.stdout
        denied = run([deno_bin, "run", str(ts), str(data)])
        assert denied.returncode != 0
        assert "Requires read access" in denied.stderr, denied.stderr
        print("deno permission-denied fail-closed ok")
        js = tmp / "main.js"
        js.write_text(FIXTURE_JS, encoding="utf-8")
        node = run(["node", str(js), str(data)])
        print(node.stdout)
        assert node.returncode == 0, node.stderr[-1000:]
        assert "node optimum=20 items=2" in node.stdout

    # ortools whole official usage: CP-SAT + GLOP cross-check
    from ortools.linear_solver import pywraplp
    from ortools.sat.python import cp_model

    model = cp_model.CpModel()
    x = model.new_int_var(0, 10, "x")
    y = model.new_int_var(0, 10, "y")
    model.add(2 * x + y <= 10)
    model.maximize(3 * x + 2 * y)
    solver = cp_model.CpSolver()
    status = solver.solve(model)
    assert status == cp_model.OPTIMAL, status
    assert solver.objective_value == 20, solver.objective_value
    print(f"cpsat optimum=20 x={solver.value(x)} "
          f"y={solver.value(y)} status=OPTIMAL")

    lp = pywraplp.Solver.CreateSolver("GLOP")
    assert lp is not None
    lx = lp.NumVar(0, 10, "x")
    ly = lp.NumVar(0, 10, "y")
    lp.Add(2 * lx + ly <= 10)
    lp.Maximize(3 * lx + 2 * ly)
    assert lp.Solve() == pywraplp.Solver.OPTIMAL
    assert abs(lp.Objective().Value() - 20) < 1e-6
    print("glop optimum=20 cross-check ok")

    print("DENO_ORTOOLS_POC deno=2.9.10 ortools=9.15.6755 "
          "optimum=20 node=authority sha256=" + DENO_SHA256[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
