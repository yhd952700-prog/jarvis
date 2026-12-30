# Real job 61: xspf to-csv (2026-12-29)
Folder of .xspf playlist files -> CSV inventory (track/location counts, has_duration, total_duration_ms) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Titles, creators, locations/paths/URLs never exported.
CLI: python -m src.cli xspf to-csv --src <folder> --out <file.csv>. Catalog 60->61 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
