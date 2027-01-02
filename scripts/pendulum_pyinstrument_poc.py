"""Batch 39 whole-official POC: pendulum + pyinstrument.

pendulum 3.3.0 (sdispater/pendulum, MIT verbatim wheel
LICENSE "Copyright (c) 2015 Sebastien Eustace" +
"Permission is hereby granted"; cp312 manylinux x86_64
wheel sha256 pinned below): official package installed
hash-verified into a temp target and run whole
(timezone-aware construct America/Tijuana, convert to
UTC, ISO parse, duration arithmetic, add months, diff,
format, invalid parse rejects). Division: shipped
date_parse/iso_time (python-dateutil) stays sole
date/ISO parsing authority -- pendulum is a queue
class-2 pinned preset only, not bundled, no second
datetime authority, src zero pendulum import.

pyinstrument 5.1.4 (joerick/pyinstrument, BSD-3-Clause
verbatim wheel LICENSE "Copyright (c) 2014-2020, Joe
Rickerby and contributors" + redistribution clauses;
cp312 manylinux x86_64 wheel sha256 pinned below):
official package installed hash-verified and run whole
(Profiler start/stop over a busy function, text report
names the function with Samples, HTML report renders).
Division: shipped performance/observability gates stay
sole performance judgement authority -- pyinstrument is
a queue class-2 pinned preset only, not bundled, no
profiling of shipped code paths, src zero import.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

WHEELS = {
    "pendulum": (
        "3.3.0",
        "pendulum-3.3.0-cp312-cp312-manylinux_2_17_x86_64"
        ".manylinux2014_x86_64.whl",
        "73d4e6cdc93ac6492445bd495303b79227ea4f7e97001a69"
        "dbcf49008a942afa",
        ("Copyright (c) 2015", "Permission is hereby granted"),
    ),
    "pyinstrument": (
        "5.1.4",
        "pyinstrument-5.1.4-cp312-cp312-manylinux2014_x86_64"
        ".manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl",
        "28adc576b56eda4ce3fd9c5773769744002c698540bb73a38"
        "f2dd295efc62d6e",
        ("Copyright (c) 2014-2020, Joe Rickerby",
         "Redistribution and use in source and binary forms"),
    ),
}

FIXTURE = r"""
import pendulum
from pyinstrument import Profiler

dt = pendulum.datetime(2027, 1, 2, 12, 0,
                       tz="America/Tijuana")
assert dt.in_timezone("UTC").isoformat() == \
    "2027-01-02T20:00:00+00:00", dt
parsed = pendulum.parse("2027-01-02T12:00:00Z")
assert parsed.isoformat() == "2027-01-02T12:00:00+00:00"
assert pendulum.duration(days=2, hours=3).in_hours() == 51
assert dt.add(months=1).isoformat().startswith("2027-02-02")
assert dt.diff(dt.add(days=2)).in_days() == 2
assert dt.format("YYYY-MM-DD HH:mm") == "2027-01-02 12:00"
rejected = False
try:
    pendulum.parse("not-a-date")
except Exception:
    rejected = True
assert rejected
print("PENDULUM_POC version=3.3.0 tz=America/Tijuana->UTC "
      "parse=iso duration_h=51 diff_d=2 invalid=rejected")


def busy():
    total = 0
    for i in range(300000):
        total += i * i
    return total


profiler = Profiler(interval=0.0001)
profiler.start()
assert busy() > 0
profiler.stop()
text = profiler.output_text(unicode=False, color=False)
assert "busy" in text, text
assert "Samples:" in text, text
html = profiler.output_html()
assert isinstance(html, str) and len(html) > 1000
print("PYINSTRUMENT_POC version=5.1.4 profile=busy "
      f"text={len(text)} html={len(html)}")
"""


def _fetch_wheel(tmp: Path, name: str) -> Path:
    version, filename, sha256, licence_marks = WHEELS[name]
    with urllib.request.urlopen(
            f"https://pypi.org/pypi/{name}/{version}/json",
            timeout=60) as resp:
        meta = json.load(resp)
    urls = [u for u in meta["urls"]
            if u["filename"] == filename]
    assert len(urls) == 1, urls
    assert urls[0]["digests"]["sha256"] == sha256
    wheel = tmp / filename
    urllib.request.urlretrieve(urls[0]["url"], wheel)
    h = hashlib.sha256()
    with open(wheel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    assert digest == sha256, digest
    with zipfile.ZipFile(wheel) as zf:
        licence_names = [n for n in zf.namelist()
                         if n.endswith("licenses/LICENSE")]
        assert len(licence_names) == 1, licence_names
        licence = zf.read(licence_names[0]).decode("utf-8")
    for mark in licence_marks:
        assert mark in licence, (name, mark)
    return wheel


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wheels = [_fetch_wheel(tmp, name) for name in WHEELS]
        target = tmp / "pylib"
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q",
             "--target", str(target)]
            + [str(w) for w in wheels],
            check=True, timeout=900)
        fixture = tmp / "fixture.py"
        fixture.write_text(FIXTURE, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(target))
        out = subprocess.run(
            [sys.executable, str(fixture)], env=env,
            check=True, capture_output=True, text=True,
            timeout=180).stdout
        assert "PENDULUM_POC version=3.3.0" in out, out
        assert "PYINSTRUMENT_POC version=5.1.4" in out, out
        print(out.strip(), flush=True)
    print("BATCH39_POC_OK pendulum+pyinstrument", flush=True)


if __name__ == "__main__":
    main()
