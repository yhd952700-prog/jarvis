# DOWNLOAD-CHECK-C 2026-12-28

Fetch-script manifest judging (restic / agent-desktop / activepieces),
continuing the installer-check-b / fetch-b stopped residual. Judging
lives in the sole authority `src/common/installer_value.py`
(`judged_fetch_entry`, `judged_sha256`, `judged_archive_file`,
`read_bounded`, `judged_final_url`); the three fetch scripts consume
it, no second copy.

Fixed (probe-proven in temp dirs, fake downloads):
- Manifest `source` unjudged: http, `file://`, credential-bearing and
  fragment https URLs downloaded as-is. Now judged https, no
  credentials/fragment, must end with `/`.
- Archive `file` unjudged: `../` traversal, absolute paths, backslash,
  `CON.zip`, `a.zip:ads` wrote outside staging. Now one plain segment,
  no traversal/ADS/Windows device stems/trailing dot.
- `sha256` unjudged: uppercase/garbage/non-str rode into comparison
  and error echo. Now canonical lowercase hex; garbage never echoed.
- Manifest/archive non-dict or missing keys crashed raw. Now one
  readable refusal.
- Symlink staging target was followed and overwrote the linked file.
  Now refused, plus parent-escape check.
- `response.read()` unbounded; redirects could downgrade to http.
  Now chunked 512 MiB cap and post-redirect https judging.
- Activepieces: pkg non-dict crashed, name/version echoed raw
  (newline), `lock_sha256` garbage echoed, forbidden scan unbounded
  `rglob` per part. Now judged, no raw echo, single bounded scan.

Guards: `tests/test_download_check_c_20261228.py` red 5 on baseline,
green 5. Narrow regression download-c + installer parity 359 passed /
2 red (sparse tree missing `scripts/`, baseline, `--noconftest`
labelled; terminal state is CI). Stock bad rows untouched.
Deployment: garbage fetch manifests now refuse staging with a readable
message. Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real downloads.
