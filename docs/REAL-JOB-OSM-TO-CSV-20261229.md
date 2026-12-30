# Real job 64: osm to-csv (2026-12-29)
Folder of .osm map files -> CSV inventory (node/way/relation/tag counts, has_bounds) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Coordinates, tag values, usernames, generator strings never exported.
CLI: python -m src.cli osm to-csv --src <folder> --out <file.csv>. Catalog 63->64 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
