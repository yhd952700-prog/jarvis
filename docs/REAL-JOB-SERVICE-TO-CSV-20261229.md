# Real job 49: service to-csv (2026-12-29)

Folder of systemd `.service` units -> CSV inventory + manifest.json.
CLI: `service to-csv --src <folder> --out <file.csv>`.
Catalog: `service-to-csv` (49 total), api/frontend not connected yet.
Only source/section/key/has_value exported, plus values for a safe
whitelist (Description/After/Wants/Type/Restart/WantedBy);
ExecStart/Environment values never exported. Bad file recorded
failed, never aborts. Output inside source refused. stdlib PSF,
no new dependency.
Half-finished: frontend entry owed, not repayment.
