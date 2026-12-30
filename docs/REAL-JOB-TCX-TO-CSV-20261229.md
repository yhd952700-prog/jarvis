# Real job 59: tcx to-csv (2026-12-29)
Folder of .tcx fitness files -> CSV inventory (activity/lap/trackpoint counts, has_heart_rate, has_position, whitelisted sport) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Heart-rate values, coordinates, timestamps never exported.
CLI: python -m src.cli tcx to-csv --src <folder> --out <file.csv>. Catalog 58->59 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
