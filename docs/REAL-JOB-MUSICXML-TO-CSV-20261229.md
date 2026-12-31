# Real job 60: musicxml to-csv (2026-12-29)
Folder of .musicxml score files -> CSV inventory (part/measure/note counts, has_lyrics, has_rest) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Work titles, part names, lyrics, pitches never exported.
CLI: python -m src.cli musicxml to-csv --src <folder> --out <file.csv>. Catalog 59->60 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
