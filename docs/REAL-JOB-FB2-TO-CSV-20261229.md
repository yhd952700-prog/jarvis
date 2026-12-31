# Real job 63: fb2 to-csv (2026-12-29)
Folder of .fb2 ebooks -> CSV inventory (section/paragraph/image/link/binary counts, has_author, has_genre) + manifest.json sha256.
Parser: existing src.common.xml_parse.parse_xml (lxml BSD-3, DOCTYPE rejected). Titles, authors, genres, body text, link targets, binary payloads never exported.
CLI: python -m src.cli fb2 to-csv --src <folder> --out <file.csv>. Catalog 62->63 same batch.
Half-finished owed: frontend entry not connected, API runner not connected (501), Hughes cannot click yet; not repayment.
