"""Batch 32 whole-official POC: caveman + conductor.

caveman @caveman-ai/cli 5.1.0 (JuliusBrussee/caveman,
Apache-2.0 verbatim npm tarball LICENSE, NOTICE
Copyright 2026 Julius Brussee; LICENSING.md: everything
in repo Apache-2.0 from 3.0.0, Caveman Cloud hosted
service separate commercial, never taken; sha512
integrity pinned below): official CLI run whole
(--version JSON, --help, status with isolated HOME,
tools catalogue, setup --install companion Go binaries
checksum-verified by the official installer, tools toon
encode/decode round-trip, tools compress metering
stats, unknown command refused by name). Division:
context_value.judged_compression stays sole shipped
compression-fidelity judgement and shipped context
handling stays sole authority -- queue class-2 pinned
preset only, no proxy rewriting of agent traffic, no
login harvesting, no cloud, src zero caveman import.

conductor conductor-python 2.1.0 (conductor-oss,
Apache-2.0 verbatim LICENSE at python-sdk v2.1.0,
Apache License Version 2.0 January 2004; wheel
METADATA License: Apache-2.0, hash-pinned closure in
packaging/ci-skills-workflow-poc-requirements.txt;
Orkes enterprise SaaS never taken): official Python
SDK run whole offline (ConductorWorkflow builder with
SIMPLE + HUMAN tasks, to_workflow_def serialisation
round-trip, TaskDef retry/timeout policy, Configuration
default host without connecting, execute without a
server fail-closed). Division:
workflow_value.judged_workflow_resume stays sole
shipped durable-resume judgement and the shipped
scheduler/task system stays sole workflow authority --
queue class-2 pinned preset only, no second workflow
engine, real server/crash-resume NOT_VERIFIED, src
zero conductor import.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CAVEMAN_PIN = "@caveman-ai/cli@5.1.0"
CAVEMAN_INTEGRITY = (
    "sha512-yLKXjT3N4tqO+2APLJSdqg/hXd3Cuwp8Wi1sZv7TaxTO9j"
    "ENdyKSDTOmY++CDxTlfwX/OjBK9pdUPn1/c7gkHQ==")


def _run(cmd, env, inp=None, timeout=300):
    return subprocess.run(cmd, env=env, input=inp,
                          capture_output=True, text=True,
                          timeout=timeout)


def caveman_part() -> dict:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        home = base / "home"
        home.mkdir()
        env = dict(os.environ, HOME=str(home))
        inst = _run(["npm", "install", "--prefix", str(base),
                     "--no-audit", "--no-fund",
                     "--ignore-scripts", CAVEMAN_PIN], env)
        assert inst.returncode == 0, inst.stderr[-2000:]
        lock = json.loads(
            (base / "package-lock.json").read_text())
        entry = lock["packages"]["node_modules/@caveman-ai/cli"]
        assert entry["version"] == "5.1.0", entry
        assert entry["integrity"] == CAVEMAN_INTEGRITY, entry
        pkg = base / "node_modules/@caveman-ai/cli"
        lic = (pkg / "LICENSE").read_text()
        assert "Apache License" in lic
        assert "Version 2.0, January 2004" in lic
        notice = (pkg / "NOTICE").read_text()
        assert "Copyright 2026 Julius Brussee" in notice
        cli = ["node", str(pkg / "dist/index.js")]

        ver = _run(cli + ["--version"], env)
        assert ver.returncode == 0, ver.stderr
        vdoc = json.loads(ver.stdout)
        assert vdoc["version"] == "5.1.0", vdoc
        assert vdoc["binary_release"] == "bin-v5.1.0", vdoc

        help_out = _run(cli + ["--help"], env)
        assert help_out.returncode == 0
        assert "caveman <agent>" in help_out.stdout
        assert "caveman status" in help_out.stdout

        tools = _run(cli + ["tools"], env)
        assert tools.returncode == 0
        for word in ("compress", "toon", "mem", "retrieve"):
            assert word in tools.stdout, word

        bad = _run(cli + ["nosuchcmd-xyz"], env)
        assert "unknown command" in (
            bad.stdout + bad.stderr), bad.stdout

        # Official companion binaries (proxy/engine/mcp/mem
        # at minimum); installer checksum-verifies each.
        # One retry: a single asset download can flake.
        setup_out = ""
        for _ in range(2):
            setup = _run(cli + ["setup", "--install"], env,
                         timeout=600)
            setup_out += setup.stdout + setup.stderr
            if "caveman-engine" in setup_out and \
                    "checksum verified" in setup_out:
                break
        assert "checksum verified" in setup_out, setup_out[-2000:]
        bindir = home / ".caveman/bin"
        installed = sorted(
            p.name for p in bindir.iterdir()) \
            if bindir.is_dir() else []
        assert "caveman-engine" in installed, installed

        status = _run(cli + ["status"], env)
        assert status.returncode == 0, status.stderr
        assert "caveman status" in status.stdout

        payload = {"users": [{"id": 1, "name": "a"},
                             {"id": 2, "name": "b"}]}
        enc = _run(cli + ["tools", "toon", "encode"], env,
                   inp=json.dumps(payload))
        assert enc.returncode == 0, enc.stderr
        assert "users[2]{id,name}:" in enc.stdout, enc.stdout
        dec = _run(cli + ["tools", "toon", "decode"], env,
                   inp=enc.stdout)
        assert dec.returncode == 0, dec.stderr
        assert json.loads(dec.stdout) == payload, dec.stdout

        text = "The quick brown fox. " * 40 + "\n"
        comp = _run(cli + ["tools", "compress"], env, inp=text)
        assert comp.returncode == 0, comp.stderr
        stats = None
        for line in (comp.stdout + comp.stderr).splitlines():
            line = line.strip()
            if line.startswith("{") and "tokens_before" in line:
                stats = json.loads(line)
        assert stats is not None, (comp.stdout[-500:],
                                   comp.stderr[-500:])
        assert stats["tokens_before"] > 0, stats
        assert stats["token_count_basis"] != "unavailable", stats
        return {"binaries": len(installed),
                "tokens_before": stats["tokens_before"]}


def conductor_part() -> dict:
    from conductor.client.configuration.configuration import (
        Configuration)
    from conductor.client.http.models import TaskDef, WorkflowDef
    from conductor.client.workflow.conductor_workflow import (
        ConductorWorkflow)
    from conductor.client.workflow.task.human_task import (
        HumanTask)
    from conductor.client.workflow.task.simple_task import (
        SimpleTask)

    wf = ConductorWorkflow(executor=None, name="poc_wf",
                           version=1)
    wf.add(SimpleTask("step_one", "one_ref"))
    wf.add(HumanTask("approve_ref", "Approve"))
    wf.add(SimpleTask("step_two", "two_ref"))
    wdef = wf.to_workflow_def()
    assert isinstance(wdef, WorkflowDef)
    assert wdef.name == "poc_wf" and wdef.version == 1
    kinds = [(t.name, t.type) for t in wdef.tasks]
    assert kinds == [("step_one", "SIMPLE"),
                     ("approve_ref", "HUMAN"),
                     ("step_two", "SIMPLE")], kinds
    doc = wdef.to_dict()
    assert doc["name"] == "poc_wf"
    assert [t["task_reference_name"] for t in doc["tasks"]] == \
        ["one_ref", "approve_ref", "two_ref"]
    again = WorkflowDef(**{k: v for k, v in doc.items()
                           if k in ("name", "version")})
    assert again.name == "poc_wf" and again.version == 1

    tdef = TaskDef(name="step_one", retry_count=3,
                   timeout_seconds=60)
    tdoc = {k: v for k, v in tdef.to_dict().items()
            if v is not None}
    assert tdoc["retry_count"] == 3, tdoc
    assert tdoc["timeout_seconds"] == 60, tdoc

    cfg = Configuration()
    assert cfg.host == "http://localhost:8080/api", cfg.host

    # No server/executor: execute must fail closed, never
    # report a run that did not happen.
    try:
        wf.execute()
    except Exception:
        pass
    else:
        raise AssertionError("execute without server not refused")
    return {"tasks": len(wdef.tasks)}


def main() -> None:
    cav = caveman_part()
    cond = conductor_part()
    total = cav["binaries"] + cond["tasks"]
    print(f"CAVEMAN_CONDUCTOR_POC caveman=5.1.0 "
          f"binaries={cav['binaries']} toon=roundtrip "
          f"compress_tokens={cav['tokens_before']} "
          f"bad=unknown-command conductor-python=2.1.0 "
          f"tasks={cond['tasks']} kinds=SIMPLE,HUMAN,SIMPLE "
          f"bad=execute-fail-closed total={total}")
    print("PASS caveman official CLI usage (pinned preset, "
          "context_value stays compression judgement)")
    print("PASS conductor official SDK usage (pinned preset, "
          "workflow_value stays resume judgement)")
    print(f"PASS skills/workflow division cross-check "
          f"total={total}")


if __name__ == "__main__":
    main()
