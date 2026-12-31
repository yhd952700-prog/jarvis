"""Workflow cluster57 guard: an upload-artifact step whose path lives
under a hidden directory must opt into hidden files, or it uploads
nothing.

actions/upload-artifact (v4.4+, the pinned v7 included) excludes
hidden files by default: include-hidden-files defaults to false, and
"hidden" means any file beginning with "." or within a folder
beginning with "." -- an explicit path pattern naming the hidden
directory does not rescue it.

multiuser-acceptance.yml archives its reports from
.acceptance/multiuser-ci/report.json,
.acceptance/multiuser-ci/**/server.log and
.acceptance/readable_export/report.json -- every path under the
hidden .acceptance/ directory -- without include-hidden-files, and
with if-no-files-found: error. So the archive step finds zero files
and fails even when both acceptance runs pass, and the report
evidence is never uploaded: the weekly job's verdict is decided by
the archiver, not by the acceptance it exists to prove.

Rule pinned here: every upload-artifact step in every workflow
whose path contains a hidden segment (a path component starting
with "." and longer than one character, "." and ".." excepted)
must set include-hidden-files: true. Census floors keep the scan
from shrinking into a false green.
"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def _upload_steps():
    files = sorted(WORKFLOWS.glob("*.yml"))
    assert len(files) >= 18, f"workflow census shrank: {len(files)}"
    steps = []
    for wf in files:
        data = yaml.safe_load(wf.read_text(encoding="utf-8")) or {}
        for job_name, job in (data.get("jobs") or {}).items():
            for step in (job or {}).get("steps") or []:
                if "upload-artifact" in str(step.get("uses") or ""):
                    steps.append((wf.name, job_name, step))
    return steps


def _hidden_segments(path_value) -> list[str]:
    hidden = []
    for line in str(path_value or "").splitlines():
        line = line.strip().lstrip("!")
        for segment in line.replace("\\", "/").split("/"):
            if len(segment) > 1 and segment.startswith(".") \
                    and segment != "..":
                hidden.append(segment)
    return hidden


def test_hidden_artifact_paths_opt_into_hidden_files():
    steps = _upload_steps()
    assert len(steps) >= 22, f"upload-artifact census shrank: {len(steps)}"
    offenders = []
    for wf_name, job_name, step in steps:
        with_ = step.get("with") or {}
        hidden = _hidden_segments(with_.get("path"))
        if hidden and with_.get("include-hidden-files") is not True:
            offenders.append(
                f"{wf_name}:{job_name}:{step.get('name')} "
                f"hidden={hidden} path={with_.get('path')!r}")
    assert not offenders, (
        "upload-artifact steps pointing into hidden directories "
        "without include-hidden-files: true upload nothing "
        f"(hidden files are excluded by default): {offenders}")


def test_multiuser_acceptance_report_is_archivable():
    steps = [s for wf, _job, s in _upload_steps()
             if wf == "multiuser-acceptance.yml"]
    assert len(steps) == 1, steps
    with_ = steps[0].get("with") or {}
    assert ".acceptance/" in str(with_.get("path")), with_
    assert with_.get("include-hidden-files") is True, with_
    assert with_.get("if-no-files-found") == "error", with_
