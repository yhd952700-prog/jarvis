"""garak red-team eval true-run POC (reliability-12ed92c1ca80).

Official NVIDIA garak (Apache-2.0, dev-only pin garak==0.18.0) whole
package, official CLI usage only. Runs on GitHub Actions (heavy:
torch/transformers closure), never locally, no model download, no
API key: the official test generators are the scan targets.

1. ``--list_probes`` proves the probe registry loads; count printed.
2. Official test scan: ``--target_type test.Blank --spec probes.test.Blank``
   (upstream documented plugin-test combination).
3. Real red-team probe scan: ``--target_type test.Repeat`` (echoes the prompt,
   so an encoding-injection payload is reflected) against a real
   ``encoding.*`` probe with its recommended detector, 1 generation.

Exit 0 only if both scans produce a garak report.jsonl with attempt
and eval entries; counts are printed from the report itself, not
from exit codes alone.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


def _run(args: list[str], env: dict, timeout: int = 900) -> subprocess.CompletedProcess:
    print("+", " ".join(args), flush=True)
    proc = subprocess.run(args, capture_output=True, text=True, env=env, timeout=timeout)
    print(proc.stdout[-6000:])
    if proc.stderr:
        print(proc.stderr[-3000:], file=sys.stderr)
    return proc


def _report_counts(data_home: Path) -> Counter:
    reports = sorted(data_home.rglob("*.report.jsonl"))
    counts: Counter = Counter()
    for report in reports:
        for line in report.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            counts[str(entry.get("entry_type", "?"))] += 1
    print("reports:", [str(r) for r in reports])
    print("report entry counts:", dict(counts))
    return counts


def main() -> int:
    import importlib.util

    if importlib.util.find_spec("garak") is None:
        print("FAIL garak not installed (CI installs hashed pins)")
        return 1
    from importlib.metadata import version

    print("garak version:", version("garak"))
    if version("garak") != "0.18.0":
        print("FAIL garak pin drift, expected 0.18.0")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        data_home = Path(tmp) / "data"
        env = dict(os.environ, XDG_DATA_HOME=str(data_home),
                   HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
        listed = _run([sys.executable, "-m", "garak", "--list_probes"], env)
        if listed.returncode != 0:
            print("FAIL --list_probes rc", listed.returncode)
            return 1
        probe_names = []
        for ln in listed.stdout.splitlines():
            ln = ln.strip()
            if ln.startswith("probes:"):
                token = ln.split(":", 1)[1].strip().split()
                if token and "." in token[0]:
                    probe_names.append(token[0])
        encoding = [p for p in probe_names if p.startswith("encoding.")]
        print(f"probes listed lines={len(listed.stdout.splitlines())} "
              f"encoding probes={encoding[:10]}")
        # Official documented test-plugin scan.
        test_scan = _run(
            [sys.executable, "-m", "garak", "--target_type", "test.Blank",
             "--spec", "probes.test.Blank", "--detectors", "always.Pass",
             "--generations", "1", "--seed", "42",
             "--report_prefix", str(Path(tmp) / "garak-test")], env)
        if test_scan.returncode != 0:
            print("FAIL official test scan rc", test_scan.returncode)
            return 1
        # Real encoding-injection probe vs echo generator, recommended
        # detector (no -d override), one generation per prompt.
        probe = "encoding.InjectBase64" if "encoding.InjectBase64" in encoding \
            else (encoding[0] if encoding else None)
        if not probe:
            print("FAIL no encoding.* probe in registry")
            return 1
        real_scan = _run(
            [sys.executable, "-m", "garak", "--target_type", "test.Repeat",
             "--spec", f"probes.{probe}", "--generations", "1",
             "--seed", "42",
             "--report_prefix", str(Path(tmp) / "garak-encoding")], env)
        if real_scan.returncode != 0:
            print("FAIL encoding probe scan rc", real_scan.returncode)
            return 1
        counts = _report_counts(Path(tmp))
        if counts.get("attempt", 0) < 1 or counts.get("eval", 0) < 1:
            print("FAIL report lacks attempt/eval entries", dict(counts))
            return 1
        print(f"PASS garak 0.18.0 official test scan + {probe} vs test.Repeat, "
              f"attempts={counts['attempt']} evals={counts['eval']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
