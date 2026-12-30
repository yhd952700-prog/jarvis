# Real job 54: torrent-to-csv (2026-12-29)
Folder of .torrent files -> CSV inventory (name, infohash, total bytes,
file count, piece length, private) + manifest.json with sha256. Stdlib
only (PSF), minimal bencode reader; no mature torrent lib in tree and
none added for a metadata inventory. Tracker/announce URLs never
exported. CLI `torrent to-csv`, catalog 53->54 same batch.
Half-finished owed: frontend entry not connected, not repayment.
