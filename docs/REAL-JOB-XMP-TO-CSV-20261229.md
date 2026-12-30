# Real job 62: xmp to-csv (2026-12-29)
Folder of .xmp sidecar files -> CSV inventory (description/property/list-item counts, has_subject, has_creator) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Property values (titles, authors, keywords, captions, GPS, paths) never exported.
CLI: python -m src.cli xmp to-csv --src <folder> --out <file.csv>. Catalog 61->62 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
