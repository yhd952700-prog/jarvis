"""Batch 43 whole-official POC: utm + webcolors.

utm 0.9.0 (Tobias Bieniek, MIT verbatim wheel
licenses/LICENSE "MIT License" + "Copyright (c)
2012-2017 Tobias Bieniek" + "Permission is hereby
granted, free of charge"; py3 wheel sha256 pinned
below, same hash as requirements.txt lock): official
package installed hash-verified into a temp target
and run whole (from_latlon north/south, to_latlon
round-trip, zone number/letter helpers, out-of-range
rejected). Division: shipped utm_convert stays sole
UTM/WGS84 conversion authority (only src importer of
utm) and geo_distance (GeographicLib) stays sole
geodesic distance/bearing authority -- queue class-2
already-declared shipped library, no second geo
authority, status exit imports nothing.

webcolors 26.12.1 (James Bennett, BSD-3-Clause
verbatim wheel licenses/LICENSE "Copyright (c) James
Bennett, and contributors." + "Redistribution and use
in source and binary forms"; py3 wheel sha256 pinned
below, same hash as requirements.txt lock): official
package installed hash-verified into a temp target
and run whole (name/hex/RGB/percent conversions,
normalize, CSS4 names, unknown name rejected; HTML5
legacy parser deliberately not exercised as an
authority). Division: shipped css_color stays sole
CSS color conversion authority (only src importer of
webcolors), css_parse (tinycss2) stays sole stylesheet
parsing authority and render_value stays sole render
judgement authority -- no second color/render
authority, status exit imports nothing.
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

WHEELS = (
    ("utm", "0.9.0", "utm-0.9.0-py3-none-any.whl",
     "767592281e457dfacd71323ac69ff38e2f290d74526af91"
     "ca0924637de0e1d53",
     ("MIT License",
      "Copyright (c) 2012-2017 Tobias Bieniek",
      "Permission is hereby granted, free of charge")),
    ("webcolors", "26.12.1",
     "webcolors-26.12.1-py3-none-any.whl",
     "ebe6cfbd9bf586f2f5c5a8e6708655955292c71f55adbaa"
     "a22a200522fa0eab4",
     ("Copyright (c) James Bennett, and contributors.",
      "Redistribution and use in source and binary "
      "forms")),
)

FIXTURE = r"""
import utm
import webcolors

east, north, zone, letter = utm.from_latlon(
    31.2304, 121.4737)
assert (zone, letter) == (51, "R"), (zone, letter)
assert abs(float(east) - 354633.649) < 0.01, east
assert abs(float(north) - 3456140.530) < 0.01, north
lat, lon = utm.to_latlon(
    float(east), float(north), zone, letter)
assert abs(float(lat) - 31.2304) < 1e-6, lat
assert abs(float(lon) - 121.4737) < 1e-6, lon
s_east, s_north, s_zone, s_letter = utm.from_latlon(
    -33.8688, 151.2093)
assert (s_zone, s_letter) == (56, "H"), (s_zone, s_letter)
assert utm.latlon_to_zone_number(31.2304, 121.4737) == 51
assert utm.latitude_to_zone_letter(31.2304) == "R"
assert utm.zone_number_to_central_longitude(51) == 123
try:
    utm.from_latlon(91, 0)
except Exception:
    pass
else:
    raise AssertionError("out-of-range latitude accepted")
print("UTM_POC version=0.9.0 zone=51R south=56H "
      "roundtrip=ok helpers=ok out_of_range=rejected")

assert webcolors.name_to_hex("rebeccapurple") == "#663399"
assert webcolors.normalize_hex("#639") == "#663399"
rgb = webcolors.hex_to_rgb("#663399")
assert tuple(rgb) == (102, 51, 153), rgb
assert webcolors.rgb_to_hex((102, 51, 153)) == "#663399"
assert webcolors.hex_to_name("#663399") == "rebeccapurple"
assert tuple(webcolors.name_to_rgb("red")) == (255, 0, 0)
percent = webcolors.hex_to_rgb_percent("#663399")
assert tuple(percent) == ("40%", "20%", "60%"), percent
assert webcolors.rgb_percent_to_hex(
    ("40%", "20%", "60%")) == "#663399"
names = webcolors.names("css4")
assert "rebeccapurple" in names and len(names) > 100, names
try:
    webcolors.name_to_hex("chucknorris")
except Exception:
    pass
else:
    raise AssertionError("unknown color name accepted")
print("WEBCOLORS_POC version=26.12.1 name=hex=rgb=ok "
      "percent=ok css4_names=%d unknown=rejected"
      % len(names))
"""


def install_wheel(tmp: Path, target: Path, spec) -> None:
    name, version, filename, sha256, marks = spec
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
    for mark in marks:
        assert mark in licence, mark
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q",
         "--no-deps", "--target", str(target), str(wheel)],
        check=True, timeout=900)


def main() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        target = tmp / "pylib"
        for spec in WHEELS:
            install_wheel(tmp, target, spec)
        fixture = tmp / "fixture.py"
        fixture.write_text(FIXTURE, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(target))
        out = subprocess.run(
            [sys.executable, str(fixture)], env=env,
            check=True, capture_output=True, text=True,
            timeout=180).stdout
    assert "UTM_POC version=0.9.0" in out, out
    assert "WEBCOLORS_POC version=26.12.1" in out, out
    print(out.strip(), flush=True)
    print("BATCH43_POC_OK utm+webcolors", flush=True)


if __name__ == "__main__":
    main()
