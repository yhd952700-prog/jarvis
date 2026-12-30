"""CLI: ``docs convert`` -- folder of documents to Markdown deliverables."""
from __future__ import annotations

import argparse
import json


def register_document_commands(sub) -> None:
    p = sub.add_parser("docs", help="document jobs (real conversion)")
    p_sub = p.add_subparsers(dest="docs_command", required=True)
    p_convert = p_sub.add_parser(
        "convert", help="convert a folder of documents to Markdown + manifest"
    )
    p_convert.add_argument("--src", required=True, help="source folder")
    p_convert.add_argument("--out", required=True, help="output folder")
    p_html = p_sub.add_parser(
        "html", help="convert a folder of Markdown notes to HTML + manifest")
    p_html.add_argument("--src", required=True, help="source folder")
    p_html.add_argument("--out", required=True, help="output folder")
    p_images = sub.add_parser("images", help="image jobs (real conversion)")
    p_images_sub = p_images.add_subparsers(dest="images_command", required=True)
    p_webp = p_images_sub.add_parser(
        "webp", help="convert a folder of images to WebP + manifest")
    p_webp.add_argument("--src", required=True, help="source folder")
    p_webp.add_argument("--out", required=True, help="output folder")
    p_webp.add_argument("--quality", type=int, default=85)
    p_resize = p_images_sub.add_parser(
        "resize", help="resize a folder of images to max width + manifest")
    p_resize.add_argument("--src", required=True, help="source folder")
    p_resize.add_argument("--out", required=True, help="output folder")
    p_resize.add_argument("--max-width", type=int, default=1600)
    p_sheet = p_images_sub.add_parser(
        "contact-sheet", help="tile a folder of images into one PNG + manifest")
    p_sheet.add_argument("--src", required=True, help="source folder")
    p_sheet.add_argument("--out", required=True, help="output png file")
    p_sheet.add_argument("--cols", type=int, default=4)
    p_sheet.add_argument("--thumb", type=int, default=320)
    p_topdf = p_images_sub.add_parser(
        "to-pdf", help="combine a folder of images into one PDF + manifest")
    p_topdf.add_argument("--src", required=True, help="source folder")
    p_topdf.add_argument("--out", required=True, help="output pdf file")
    p_strip = p_images_sub.add_parser(
        "strip-metadata",
        help="copy a folder of images with EXIF/GPS metadata removed + manifest")
    p_strip.add_argument("--src", required=True, help="source folder")
    p_strip.add_argument("--out", required=True, help="output folder")
    p_pdf = sub.add_parser("pdf", help="pdf jobs (real merge)")
    p_pdf_sub = p_pdf.add_subparsers(dest="pdf_command", required=True)
    p_merge = p_pdf_sub.add_parser(
        "merge", help="merge a folder of PDFs into one PDF + manifest")
    p_merge.add_argument("--src", required=True, help="source folder")
    p_merge.add_argument("--out", required=True, help="output pdf file")
    p_split = p_pdf_sub.add_parser(
        "split", help="split a folder of PDFs into single-page PDFs + manifest")
    p_split.add_argument("--src", required=True, help="source folder")
    p_split.add_argument("--out", required=True, help="output folder")
    p_extract = p_pdf_sub.add_parser(
        "extract", help="extract text layer of a folder of PDFs to txt + manifest")
    p_extract.add_argument("--src", required=True, help="source folder")
    p_extract.add_argument("--out", required=True, help="output folder")
    p_sheets = sub.add_parser("sheets", help="spreadsheet jobs (real merge)")
    p_sheets_sub = p_sheets.add_subparsers(dest="sheets_command", required=True)
    p_smerge = p_sheets_sub.add_parser(
        "merge", help="merge a folder of xlsx/csv into one workbook + manifest")
    p_smerge.add_argument("--src", required=True, help="source folder")
    p_smerge.add_argument("--out", required=True, help="output xlsx file")
    p_stocsv = p_sheets_sub.add_parser(
        "to-csv", help="export every sheet of a folder of xlsx to CSV + manifest")
    p_stocsv.add_argument("--src", required=True, help="source folder")
    p_stocsv.add_argument("--out", required=True, help="output folder")
    p_qr = sub.add_parser("qr", help="qr jobs (real batch generation)")
    p_qr_sub = p_qr.add_subparsers(dest="qr_command", required=True)
    p_qbatch = p_qr_sub.add_parser(
        "batch", help="batch-generate QR PNGs from a name,content CSV + manifest")
    p_qbatch.add_argument("--src", required=True, help="source csv file")
    p_qbatch.add_argument("--out", required=True, help="output folder")
    p_archive = sub.add_parser("archive", help="archive jobs (real packing)")
    p_archive_sub = p_archive.add_subparsers(dest="archive_command", required=True)
    p_zip = p_archive_sub.add_parser(
        "zip", help="pack a folder into a delivery ZIP + manifest")
    p_zip.add_argument("--src", required=True, help="source folder")
    p_zip.add_argument("--out", required=True, help="output zip file")
    p_unzip = p_archive_sub.add_parser(
        "unzip", help="safely extract a ZIP into a folder + manifest")
    p_unzip.add_argument("--src", required=True, help="source zip file")
    p_unzip.add_argument("--out", required=True, help="output folder")
    p_files = sub.add_parser("files", help="file jobs (real scanning)")
    p_files_sub = p_files.add_subparsers(dest="files_command", required=True)
    p_dup = p_files_sub.add_parser(
        "duplicates", help="scan a folder for duplicate files, report only")
    p_dup.add_argument("--src", required=True, help="source folder")
    p_dup.add_argument("--out", required=True, help="output report json file")
    p_contacts = sub.add_parser("contacts", help="contact jobs (real export)")
    p_contacts_sub = p_contacts.add_subparsers(dest="contacts_command", required=True)
    p_ctocsv = p_contacts_sub.add_parser(
        "to-csv", help="export a folder of vCard (.vcf) contacts to CSV + manifest")
    p_ctocsv.add_argument("--src", required=True, help="source folder")
    p_ctocsv.add_argument("--out", required=True, help="output csv file")
    p_cmerge = p_contacts_sub.add_parser(
        "merge", help="merge a folder of vCard (.vcf) contacts into one .vcf + manifest")
    p_cmerge.add_argument("--src", required=True, help="source folder")
    p_cmerge.add_argument("--out", required=True, help="output vcf file")
    p_calendar = sub.add_parser("calendar", help="calendar jobs (real export)")
    p_calendar_sub = p_calendar.add_subparsers(dest="calendar_command", required=True)
    p_caltocsv = p_calendar_sub.add_parser(
        "to-csv", help="export a folder of iCalendar (.ics) events to CSV + manifest")
    p_caltocsv.add_argument("--src", required=True, help="source folder")
    p_caltocsv.add_argument("--out", required=True, help="output csv file")
    p_calmerge = p_calendar_sub.add_parser(
        "merge", help="merge a folder of iCalendar (.ics) into one .ics + manifest")
    p_calmerge.add_argument("--src", required=True, help="source folder")
    p_calmerge.add_argument("--out", required=True, help="output ics file")
    p_mail = sub.add_parser("mail", help="mail jobs (real export)")
    p_mail_sub = p_mail.add_subparsers(dest="mail_command", required=True)
    p_mtocsv = p_mail_sub.add_parser(
        "to-csv", help="export a folder of email (.eml) messages to CSV + manifest")
    p_mtocsv.add_argument("--src", required=True, help="source folder")
    p_mtocsv.add_argument("--out", required=True, help="output csv file")
    p_plist = sub.add_parser("plist", help="plist jobs (real conversion)")
    p_plist_sub = p_plist.add_subparsers(dest="plist_command", required=True)
    p_ptojson = p_plist_sub.add_parser(
        "to-json", help="convert a folder of plist (.plist) to JSON + manifest")
    p_ptojson.add_argument("--src", required=True, help="source folder")
    p_ptojson.add_argument("--out", required=True, help="output folder")
    p_json = sub.add_parser("json", help="json jobs (real export)")
    p_json_sub = p_json.add_subparsers(dest="json_command", required=True)
    p_jtocsv = p_json_sub.add_parser(
        "to-csv", help="export a folder of JSON records (.json/.jsonl) to CSV + manifest")
    p_jtocsv.add_argument("--src", required=True, help="source folder")
    p_jtocsv.add_argument("--out", required=True, help="output csv file")
    p_yaml = sub.add_parser("yaml", help="yaml jobs (real conversion)")
    p_yaml_sub = p_yaml.add_subparsers(dest="yaml_command", required=True)
    p_ytojson = p_yaml_sub.add_parser(
        "to-json", help="convert a folder of YAML (.yaml/.yml) to JSON + manifest")
    p_ytojson.add_argument("--src", required=True, help="source folder")
    p_ytojson.add_argument("--out", required=True, help="output folder")
    p_toml = sub.add_parser("toml", help="toml jobs (real conversion)")
    p_toml_sub = p_toml.add_subparsers(dest="toml_command", required=True)
    p_ttojson = p_toml_sub.add_parser(
        "to-json", help="convert a folder of TOML (.toml) to JSON + manifest")
    p_ttojson.add_argument("--src", required=True, help="source folder")
    p_ttojson.add_argument("--out", required=True, help="output folder")
    p_text = sub.add_parser("text", help="text jobs (real merging)")
    p_text_sub = p_text.add_subparsers(dest="text_command", required=True)
    p_tmerge = p_text_sub.add_parser(
        "merge", help="merge a folder of txt/md notes into one file + manifest")
    p_tmerge.add_argument("--src", required=True, help="source folder")
    p_tmerge.add_argument("--out", required=True, help="output md file")
    p_xml = sub.add_parser("xml", help="xml jobs (real conversion)")
    p_xml_sub = p_xml.add_subparsers(dest="xml_command", required=True)
    p_xtojson = p_xml_sub.add_parser(
        "to-json", help="convert a folder of XML (.xml) to JSON + manifest")
    p_xtojson.add_argument("--src", required=True, help="source folder")
    p_xtojson.add_argument("--out", required=True, help="output folder")
    p_ini = sub.add_parser("ini", help="ini jobs (real conversion)")
    p_ini_sub = p_ini.add_subparsers(dest="ini_command", required=True)
    p_itojson = p_ini_sub.add_parser(
        "to-json", help="convert a folder of INI/CFG (.ini/.cfg) to JSON + manifest")
    p_itojson.add_argument("--src", required=True, help="source folder")
    p_itojson.add_argument("--out", required=True, help="output folder")
    p_csv = sub.add_parser("csv", help="csv jobs (real conversion)")
    p_csv_sub = p_csv.add_subparsers(dest="csv_command", required=True)
    p_ctojson = p_csv_sub.add_parser(
        "to-json", help="convert a folder of CSV (.csv) to JSON + manifest")
    p_ctojson.add_argument("--src", required=True, help="source folder")
    p_ctojson.add_argument("--out", required=True, help="output folder")
    p_sqlite = sub.add_parser("sqlite", help="sqlite jobs (real export)")
    p_sqlite_sub = p_sqlite.add_subparsers(dest="sqlite_command", required=True)
    p_stocsv = p_sqlite_sub.add_parser(
        "to-csv", help="export every table of a folder of SQLite DBs to CSV + manifest")
    p_stocsv.add_argument("--src", required=True, help="source folder")
    p_stocsv.add_argument("--out", required=True, help="output folder")
    p_bookmarks = sub.add_parser("bookmarks", help="bookmark jobs (real export)")
    p_bookmarks_sub = p_bookmarks.add_subparsers(dest="bookmarks_command", required=True)
    p_btocsv = p_bookmarks_sub.add_parser(
        "to-csv", help="export a folder of browser bookmark HTML to CSV + manifest")
    p_btocsv.add_argument("--src", required=True, help="source folder")
    p_btocsv.add_argument("--out", required=True, help="output csv file")
    p_feeds = sub.add_parser("feeds", help="feed jobs (real export)")
    p_feeds_sub = p_feeds.add_subparsers(dest="feeds_command", required=True)
    p_ftocsv = p_feeds_sub.add_parser(
        "to-csv", help="export a folder of RSS/Atom feed files to CSV + manifest")
    p_ftocsv.add_argument("--src", required=True, help="source folder")
    p_ftocsv.add_argument("--out", required=True, help="output csv file")
    p_subs = sub.add_parser("subtitles", help="subtitle jobs (real export)")
    p_subs_sub = p_subs.add_subparsers(dest="subtitles_command", required=True)
    p_stocsv2 = p_subs_sub.add_parser(
        "to-csv", help="export a folder of subtitle files to CSV + manifest")
    p_stocsv2.add_argument("--src", required=True, help="source folder")
    p_stocsv2.add_argument("--out", required=True, help="output csv file")
    p_gpx = sub.add_parser("gpx", help="gpx jobs (real export)")
    p_gpx_sub = p_gpx.add_subparsers(dest="gpx_command", required=True)
    p_gtocsv = p_gpx_sub.add_parser(
        "to-csv", help="export a folder of GPX tracks to CSV + manifest")
    p_gtocsv.add_argument("--src", required=True, help="source folder")
    p_gtocsv.add_argument("--out", required=True, help="output csv file")
    p_geojson = sub.add_parser("geojson", help="geojson jobs (real export)")
    p_geojson_sub = p_geojson.add_subparsers(
        dest="geojson_command", required=True)
    p_gjtocsv = p_geojson_sub.add_parser(
        "to-csv", help="export a folder of GeoJSON features to CSV + manifest")
    p_gjtocsv.add_argument("--src", required=True, help="source folder")
    p_gjtocsv.add_argument("--out", required=True, help="output csv file")
    p_har = sub.add_parser("har", help="har jobs (real export)")
    p_har_sub = p_har.add_subparsers(dest="har_command", required=True)
    p_htocsv = p_har_sub.add_parser(
        "to-csv", help="export a folder of HAR captures to CSV + manifest")
    p_htocsv.add_argument("--src", required=True, help="source folder")
    p_htocsv.add_argument("--out", required=True, help="output csv file")
    p_opml = sub.add_parser("opml", help="opml jobs (real export)")
    p_opml_sub = p_opml.add_subparsers(dest="opml_command", required=True)
    p_otocsv = p_opml_sub.add_parser(
        "to-csv", help="export a folder of OPML outlines to CSV + manifest")
    p_otocsv.add_argument("--src", required=True, help="source folder")
    p_otocsv.add_argument("--out", required=True, help="output csv file")
    p_mbox = sub.add_parser("mbox", help="mbox jobs (real export)")
    p_mbox_sub = p_mbox.add_subparsers(dest="mbox_command", required=True)
    p_mtocsv = p_mbox_sub.add_parser(
        "to-csv", help="export a folder of mbox archives to CSV + manifest")
    p_mtocsv.add_argument("--src", required=True, help="source folder")
    p_mtocsv.add_argument("--out", required=True, help="output csv file")
    p_tsv = sub.add_parser("tsv", help="tsv jobs (real conversion)")
    p_tsv_sub = p_tsv.add_subparsers(dest="tsv_command", required=True)
    p_ttocsv = p_tsv_sub.add_parser(
        "to-csv", help="merge a folder of TSV tables (.tsv) into one CSV + manifest")
    p_ttocsv.add_argument("--src", required=True, help="source folder")
    p_ttocsv.add_argument("--out", required=True, help="output csv file")
    p_epub = sub.add_parser("epub", help="epub jobs (real export)")
    p_epub_sub = p_epub.add_subparsers(dest="epub_command", required=True)
    p_etocsv = p_epub_sub.add_parser(
        "to-csv", help="export a folder of EPUB book metadata to CSV + manifest")
    p_etocsv.add_argument("--src", required=True, help="source folder")
    p_etocsv.add_argument("--out", required=True, help="output csv file")
    p_wav = sub.add_parser("wav", help="wav jobs (real export)")
    p_wav_sub = p_wav.add_subparsers(dest="wav_command", required=True)
    p_wtocsv = p_wav_sub.add_parser(
        "to-csv", help="export a folder of WAV audio inventory to CSV + manifest")
    p_wtocsv.add_argument("--src", required=True, help="source folder")
    p_wtocsv.add_argument("--out", required=True, help="output csv file")
    p_tar = sub.add_parser("tar", help="tar jobs (real export)")
    p_tar_sub = p_tar.add_subparsers(dest="tar_command", required=True)
    p_tartocsv = p_tar_sub.add_parser(
        "to-csv", help="export a folder of tar archive members to CSV + manifest")
    p_tartocsv.add_argument("--src", required=True, help="source folder")
    p_tartocsv.add_argument("--out", required=True, help="output csv file")
    p_zip = sub.add_parser("zip", help="zip jobs (real export)")
    p_zip_sub = p_zip.add_subparsers(dest="zip_command", required=True)
    p_ziptocsv = p_zip_sub.add_parser(
        "to-csv", help="export a folder of zip archive members to CSV + manifest")
    p_ziptocsv.add_argument("--src", required=True, help="source folder")
    p_ziptocsv.add_argument("--out", required=True, help="output csv file")
    p_cert = sub.add_parser("cert", help="cert jobs (real export)")
    p_cert_sub = p_cert.add_subparsers(dest="cert_command", required=True)
    p_certtocsv = p_cert_sub.add_parser(
        "to-csv", help="export a folder of X.509 certificates to CSV + manifest")
    p_certtocsv.add_argument("--src", required=True, help="source folder")
    p_certtocsv.add_argument("--out", required=True, help="output csv file")
    p_shortcut = sub.add_parser("shortcut", help="shortcut jobs (real export)")
    p_shortcut_sub = p_shortcut.add_subparsers(dest="shortcut_command", required=True)
    p_shortcuttocsv = p_shortcut_sub.add_parser(
        "to-csv", help="export a folder of web shortcuts to CSV + manifest")
    p_shortcuttocsv.add_argument("--src", required=True, help="source folder")
    p_shortcuttocsv.add_argument("--out", required=True, help="output csv file")
    p_env = sub.add_parser("env", help="env jobs (real export)")
    p_env_sub = p_env.add_subparsers(dest="env_command", required=True)
    p_envtocsv = p_env_sub.add_parser(
        "to-csv", help="export a folder of .env keys to CSV + manifest")
    p_envtocsv.add_argument("--src", required=True, help="source folder")
    p_envtocsv.add_argument("--out", required=True, help="output csv file")
    p_desktop = sub.add_parser("desktop", help="desktop jobs (real export)")
    p_desktop_sub = p_desktop.add_subparsers(dest="desktop_command", required=True)
    p_desktoptocsv = p_desktop_sub.add_parser(
        "to-csv", help="export a folder of .desktop launchers to CSV + manifest")
    p_desktoptocsv.add_argument("--src", required=True, help="source folder")
    p_desktoptocsv.add_argument("--out", required=True, help="output csv file")
    p_reg = sub.add_parser("reg", help="reg jobs (real export)")
    p_reg_sub = p_reg.add_subparsers(dest="reg_command", required=True)
    p_regtocsv = p_reg_sub.add_parser(
        "to-csv", help="export a folder of .reg files to CSV + manifest")
    p_regtocsv.add_argument("--src", required=True, help="source folder")
    p_regtocsv.add_argument("--out", required=True, help="output csv file")
    p_service = sub.add_parser("service", help="service jobs (real export)")
    p_service_sub = p_service.add_subparsers(dest="service_command", required=True)
    p_servicetocsv = p_service_sub.add_parser(
        "to-csv", help="export a folder of .service units to CSV + manifest")
    p_servicetocsv.add_argument("--src", required=True, help="source folder")
    p_servicetocsv.add_argument("--out", required=True, help="output csv file")
    p_cron = sub.add_parser("cron", help="cron jobs (real export)")
    p_cron_sub = p_cron.add_subparsers(dest="cron_command", required=True)
    p_crontocsv = p_cron_sub.add_parser(
        "to-csv", help="export a folder of crontab files to CSV + manifest")
    p_crontocsv.add_argument("--src", required=True, help="source folder")
    p_crontocsv.add_argument("--out", required=True, help="output csv file")
    p_hosts = sub.add_parser("hosts", help="hosts files (real export)")
    p_hosts_sub = p_hosts.add_subparsers(dest="hosts_command", required=True)
    p_hoststocsv = p_hosts_sub.add_parser(
        "to-csv", help="export a folder of hosts files to CSV + manifest")
    p_hoststocsv.add_argument("--src", required=True, help="source folder")
    p_hoststocsv.add_argument("--out", required=True, help="output csv file")
    p_patch = sub.add_parser("patch", help="patch/diff files (real export)")
    p_patch_sub = p_patch.add_subparsers(dest="patch_command", required=True)
    p_patchtocsv = p_patch_sub.add_parser(
        "to-csv", help="export a folder of patch/diff files to CSV + manifest")
    p_patchtocsv.add_argument("--src", required=True, help="source folder")
    p_patchtocsv.add_argument("--out", required=True, help="output csv file")
    p_log = sub.add_parser("log", help="log files (real export)")
    p_log_sub = p_log.add_subparsers(dest="log_command", required=True)
    p_logtocsv = p_log_sub.add_parser(
        "to-csv", help="export a folder of log files to CSV + manifest")
    p_logtocsv.add_argument("--src", required=True, help="source folder")
    p_logtocsv.add_argument("--out", required=True, help="output csv file")
    p_torrent = sub.add_parser("torrent", help="torrent files (real export)")
    p_torrent_sub = p_torrent.add_subparsers(dest="torrent_command", required=True)
    p_torrenttocsv = p_torrent_sub.add_parser(
        "to-csv", help="export a folder of torrent files to CSV + manifest")
    p_torrenttocsv.add_argument("--src", required=True, help="source folder")
    p_torrenttocsv.add_argument("--out", required=True, help="output csv file")
    p_cue = sub.add_parser("cue", help="cue sheets (real export)")
    p_cue_sub = p_cue.add_subparsers(dest="cue_command", required=True)
    p_cuetocsv = p_cue_sub.add_parser(
        "to-csv", help="export a folder of cue sheets to CSV + manifest")
    p_cuetocsv.add_argument("--src", required=True, help="source folder")
    p_cuetocsv.add_argument("--out", required=True, help="output csv file")
    p_m3u = sub.add_parser("m3u", help="m3u playlists (real export)")
    p_m3u_sub = p_m3u.add_subparsers(dest="m3u_command", required=True)
    p_m3utocsv = p_m3u_sub.add_parser(
        "to-csv", help="export a folder of m3u playlists to CSV + manifest")
    p_m3utocsv.add_argument("--src", required=True, help="source folder")
    p_m3utocsv.add_argument("--out", required=True, help="output csv file")
    p_kml = sub.add_parser("kml", help="kml map files (real export)")
    p_kml_sub = p_kml.add_subparsers(dest="kml_command", required=True)
    p_kmltocsv = p_kml_sub.add_parser(
        "to-csv", help="export a folder of kml map files to CSV + manifest")
    p_kmltocsv.add_argument("--src", required=True, help="source folder")
    p_kmltocsv.add_argument("--out", required=True, help="output csv file")
    p_svg = sub.add_parser("svg", help="svg images (real export)")
    p_svg_sub = p_svg.add_subparsers(dest="svg_command", required=True)
    p_svgtocsv = p_svg_sub.add_parser(
        "to-csv", help="export a folder of svg images to CSV + manifest")
    p_svgtocsv.add_argument("--src", required=True, help="source folder")
    p_svgtocsv.add_argument("--out", required=True, help="output csv file")
    p_tcx = sub.add_parser("tcx", help="tcx fitness files (real export)")
    p_tcx_sub = p_tcx.add_subparsers(dest="tcx_command", required=True)
    p_tcxtocsv = p_tcx_sub.add_parser(
        "to-csv", help="export a folder of tcx fitness files to CSV + manifest")
    p_tcxtocsv.add_argument("--src", required=True, help="source folder")
    p_tcxtocsv.add_argument("--out", required=True, help="output csv file")
    p_musicxml = sub.add_parser("musicxml", help="musicxml score files (real export)")
    p_musicxml_sub = p_musicxml.add_subparsers(dest="musicxml_command", required=True)
    p_musicxmltocsv = p_musicxml_sub.add_parser(
        "to-csv", help="export a folder of musicxml score files to CSV + manifest")
    p_musicxmltocsv.add_argument("--src", required=True, help="source folder")
    p_musicxmltocsv.add_argument("--out", required=True, help="output csv file")
    p_xspf = sub.add_parser("xspf", help="xspf playlist files (real export)")
    p_xspf_sub = p_xspf.add_subparsers(dest="xspf_command", required=True)
    p_xspftocsv = p_xspf_sub.add_parser(
        "to-csv", help="export a folder of xspf playlist files to CSV + manifest")
    p_xspftocsv.add_argument("--src", required=True, help="source folder")
    p_xspftocsv.add_argument("--out", required=True, help="output csv file")
    p_xmp = sub.add_parser("xmp", help="xmp sidecar files (real export)")
    p_xmp_sub = p_xmp.add_subparsers(dest="xmp_command", required=True)
    p_xmptocsv = p_xmp_sub.add_parser(
        "to-csv", help="export a folder of xmp sidecar files to CSV + manifest")
    p_xmptocsv.add_argument("--src", required=True, help="source folder")
    p_xmptocsv.add_argument("--out", required=True, help="output csv file")
    p_fb2 = sub.add_parser("fb2", help="fb2 ebook files (real export)")
    p_fb2_sub = p_fb2.add_subparsers(dest="fb2_command", required=True)
    p_fb2tocsv = p_fb2_sub.add_parser(
        "to-csv", help="export a folder of fb2 ebook files to CSV + manifest")
    p_fb2tocsv.add_argument("--src", required=True, help="source folder")
    p_fb2tocsv.add_argument("--out", required=True, help="output csv file")
    p_osm = sub.add_parser("osm", help="osm map files (real export)")
    p_osm_sub = p_osm.add_subparsers(dest="osm_command", required=True)
    p_osmtocsv = p_osm_sub.add_parser(
        "to-csv", help="export a folder of osm map files to CSV + manifest")
    p_osmtocsv.add_argument("--src", required=True, help="source folder")
    p_osmtocsv.add_argument("--out", required=True, help="output csv file")
    p_tmx = sub.add_parser("tmx", help="tmx tiled map files (real export)")
    p_tmx_sub = p_tmx.add_subparsers(dest="tmx_command", required=True)
    p_tmxtocsv = p_tmx_sub.add_parser(
        "to-csv", help="export a folder of tmx tiled map files to CSV + manifest")
    p_tmxtocsv.add_argument("--src", required=True, help="source folder")
    p_tmxtocsv.add_argument("--out", required=True, help="output csv file")
    p_dae = sub.add_parser("dae", help="dae collada 3d files (real export)")
    p_dae_sub = p_dae.add_subparsers(dest="dae_command", required=True)
    p_daetocsv = p_dae_sub.add_parser(
        "to-csv", help="export a folder of dae collada files to CSV + manifest")
    p_daetocsv.add_argument("--src", required=True, help="source folder")
    p_daetocsv.add_argument("--out", required=True, help="output csv file")
    p_gltf = sub.add_parser("gltf", help="gltf 3d files (real export)")
    p_gltf_sub = p_gltf.add_subparsers(dest="gltf_command", required=True)
    p_gltftocsv = p_gltf_sub.add_parser(
        "to-csv", help="export a folder of gltf files to CSV + manifest")
    p_gltftocsv.add_argument("--src", required=True, help="source folder")
    p_gltftocsv.add_argument("--out", required=True, help="output csv file")
    p_obj = sub.add_parser("obj", help="obj wavefront 3d files (real export)")
    p_obj_sub = p_obj.add_subparsers(dest="obj_command", required=True)
    p_objtocsv = p_obj_sub.add_parser(
        "to-csv", help="export a folder of obj wavefront files to CSV + manifest")
    p_objtocsv.add_argument("--src", required=True, help="source folder")
    p_objtocsv.add_argument("--out", required=True, help="output csv file")
    p_stl = sub.add_parser("stl", help="stl 3d mesh files (real export)")
    p_stl_sub = p_stl.add_subparsers(dest="stl_command", required=True)
    p_stltocsv = p_stl_sub.add_parser(
        "to-csv", help="export a folder of stl files to CSV + manifest")
    p_stltocsv.add_argument("--src", required=True, help="source folder")
    p_stltocsv.add_argument("--out", required=True, help="output csv file")
    p_ply = sub.add_parser("ply", help="ply polygon files (real export)")
    p_ply_sub = p_ply.add_subparsers(dest="ply_command", required=True)
    p_plytocsv = p_ply_sub.add_parser(
        "to-csv", help="export a folder of ply files to CSV + manifest")
    p_plytocsv.add_argument("--src", required=True, help="source folder")
    p_plytocsv.add_argument("--out", required=True, help="output csv file")
    p_dxf = sub.add_parser("dxf", help="dxf cad drawing files (real export)")
    p_dxf_sub = p_dxf.add_subparsers(dest="dxf_command", required=True)
    p_dxftocsv = p_dxf_sub.add_parser(
        "to-csv", help="export a folder of dxf files to CSV + manifest")
    p_dxftocsv.add_argument("--src", required=True, help="source folder")
    p_dxftocsv.add_argument("--out", required=True, help="output csv file")
    p_step = sub.add_parser("step", help="step cad exchange files (real export)")
    p_step_sub = p_step.add_subparsers(dest="step_command", required=True)
    p_steptocsv = p_step_sub.add_parser(
        "to-csv", help="export a folder of step files to CSV + manifest")
    p_steptocsv.add_argument("--src", required=True, help="source folder")
    p_steptocsv.add_argument("--out", required=True, help="output csv file")
    p_iges = sub.add_parser("iges", help="iges cad exchange files (real export)")
    p_iges_sub = p_iges.add_subparsers(dest="iges_command", required=True)
    p_igestocsv = p_iges_sub.add_parser(
        "to-csv", help="export a folder of iges files to CSV + manifest")
    p_igestocsv.add_argument("--src", required=True, help="source folder")
    p_igestocsv.add_argument("--out", required=True, help="output csv file")
    p_off = sub.add_parser("off", help="off 3d files (real export)")
    p_off_sub = p_off.add_subparsers(dest="off_command", required=True)
    p_offtocsv = p_off_sub.add_parser(
        "to-csv", help="export a folder of off files to CSV + manifest")
    p_offtocsv.add_argument("--src", required=True, help="source folder")
    p_offtocsv.add_argument("--out", required=True, help="output csv file")
    p_x3d = sub.add_parser("x3d", help="x3d 3d files (real export)")
    p_x3d_sub = p_x3d.add_subparsers(dest="x3d_command", required=True)
    p_x3dtocsv = p_x3d_sub.add_parser(
        "to-csv", help="export a folder of x3d files to CSV + manifest")
    p_x3dtocsv.add_argument("--src", required=True, help="source folder")
    p_x3dtocsv.add_argument("--out", required=True, help="output csv file")
    p_wrl = sub.add_parser("wrl", help="wrl vrml 3d files (real export)")
    p_wrl_sub = p_wrl.add_subparsers(dest="wrl_command", required=True)
    p_wrltocsv = p_wrl_sub.add_parser(
        "to-csv", help="export a folder of wrl files to CSV + manifest")
    p_wrltocsv.add_argument("--src", required=True, help="source folder")
    p_wrltocsv.add_argument("--out", required=True, help="output csv file")
    p_bib = sub.add_parser("bib", help="bib bibtex files (real export)")
    p_bib_sub = p_bib.add_subparsers(dest="bib_command", required=True)
    p_bibtocsv = p_bib_sub.add_parser(
        "to-csv", help="export a folder of bib files to CSV + manifest")
    p_bibtocsv.add_argument("--src", required=True, help="source folder")
    p_bibtocsv.add_argument("--out", required=True, help="output csv file")
    p_ris = sub.add_parser("ris", help="ris citation files (real export)")
    p_ris_sub = p_ris.add_subparsers(dest="ris_command", required=True)
    p_ristocsv = p_ris_sub.add_parser(
        "to-csv", help="export a folder of ris files to CSV + manifest")
    p_ristocsv.add_argument("--src", required=True, help="source folder")
    p_ristocsv.add_argument("--out", required=True, help="output csv file")
    p_enw = sub.add_parser("enw", help="enw endnote files (real export)")
    p_enw_sub = p_enw.add_subparsers(dest="enw_command", required=True)
    p_enwtocsv = p_enw_sub.add_parser(
        "to-csv", help="export a folder of enw files to CSV + manifest")
    p_enwtocsv.add_argument("--src", required=True, help="source folder")
    p_enwtocsv.add_argument("--out", required=True, help="output csv file")
    p_nbib = sub.add_parser("nbib", help="nbib pubmed files (real export)")
    p_nbib_sub = p_nbib.add_subparsers(dest="nbib_command", required=True)
    p_nbibtocsv = p_nbib_sub.add_parser(
        "to-csv", help="export a folder of nbib files to CSV + manifest")
    p_nbibtocsv.add_argument("--src", required=True, help="source folder")
    p_nbibtocsv.add_argument("--out", required=True, help="output csv file")
    p_ciw = sub.add_parser("ciw", help="ciw endnote import files (real export)")
    p_ciw_sub = p_ciw.add_subparsers(dest="ciw_command", required=True)
    p_ciwtocsv = p_ciw_sub.add_parser(
        "to-csv", help="export a folder of ciw files to CSV + manifest")
    p_ciwtocsv.add_argument("--src", required=True, help="source folder")
    p_ciwtocsv.add_argument("--out", required=True, help="output csv file")
    p_ged = sub.add_parser("ged", help="ged gedcom genealogy files (real export)")
    p_ged_sub = p_ged.add_subparsers(dest="ged_command", required=True)
    p_gedtocsv = p_ged_sub.add_parser(
        "to-csv", help="export a folder of ged files to CSV + manifest")
    p_gedtocsv.add_argument("--src", required=True, help="source folder")
    p_gedtocsv.add_argument("--out", required=True, help="output csv file")
    p_lrc = sub.add_parser("lrc", help="lrc timed lyrics files (real export)")
    p_lrc_sub = p_lrc.add_subparsers(dest="lrc_command", required=True)
    p_lrctocsv = p_lrc_sub.add_parser(
        "to-csv", help="export a folder of lrc files to CSV + manifest")
    p_lrctocsv.add_argument("--src", required=True, help="source folder")
    p_lrctocsv.add_argument("--out", required=True, help="output csv file")
    p_tex = sub.add_parser("tex", help="tex latex files (real export)")
    p_tex_sub = p_tex.add_subparsers(dest="tex_command", required=True)
    p_textocsv = p_tex_sub.add_parser(
        "to-csv", help="export a folder of tex files to CSV + manifest")
    p_textocsv.add_argument("--src", required=True, help="source folder")
    p_textocsv.add_argument("--out", required=True, help="output csv file")
    p_adoc = sub.add_parser("adoc", help="adoc asciidoc files (real export)")
    p_adoc_sub = p_adoc.add_subparsers(dest="adoc_command", required=True)
    p_adoctocsv = p_adoc_sub.add_parser(
        "to-csv", help="export a folder of adoc files to CSV + manifest")
    p_adoctocsv.add_argument("--src", required=True, help="source folder")
    p_adoctocsv.add_argument("--out", required=True, help="output csv file")
    p_rst = sub.add_parser("rst", help="rst restructuredtext files (real export)")
    p_rst_sub = p_rst.add_subparsers(dest="rst_command", required=True)
    p_rsttocsv = p_rst_sub.add_parser(
        "to-csv", help="export a folder of rst files to CSV + manifest")
    p_rsttocsv.add_argument("--src", required=True, help="source folder")
    p_rsttocsv.add_argument("--out", required=True, help="output csv file")
    p_org = sub.add_parser("orgmode", help="orgmode org-mode files (real export)")
    p_org_sub = p_org.add_subparsers(dest="orgmode_command", required=True)
    p_orgtocsv = p_org_sub.add_parser(
        "to-csv", help="export a folder of org files to CSV + manifest")
    p_orgtocsv.add_argument("--src", required=True, help="source folder")
    p_orgtocsv.add_argument("--out", required=True, help="output csv file")
    p_textile = sub.add_parser("textile", help="textile markup files (real export)")
    p_textile_sub = p_textile.add_subparsers(dest="textile_command", required=True)
    p_textiletocsv = p_textile_sub.add_parser(
        "to-csv", help="export a folder of textile files to CSV + manifest")
    p_textiletocsv.add_argument("--src", required=True, help="source folder")
    p_textiletocsv.add_argument("--out", required=True, help="output csv file")
    p_pod = sub.add_parser("pod", help="pod perl documentation files (real export)")
    p_pod_sub = p_pod.add_subparsers(dest="pod_command", required=True)
    p_podtocsv = p_pod_sub.add_parser(
        "to-csv", help="export a folder of pod files to CSV + manifest")
    p_podtocsv.add_argument("--src", required=True, help="source folder")
    p_podtocsv.add_argument("--out", required=True, help="output csv file")
    p_creole = sub.add_parser("creole", help="creole wiki markup files (real export)")
    p_creole_sub = p_creole.add_subparsers(dest="creole_command", required=True)
    p_creoletocsv = p_creole_sub.add_parser(
        "to-csv", help="export a folder of creole files to CSV + manifest")
    p_creoletocsv.add_argument("--src", required=True, help="source folder")
    p_creoletocsv.add_argument("--out", required=True, help="output csv file")
    p_mediawiki = sub.add_parser("mediawiki", help="mediawiki wikitext files (real export)")
    p_mediawiki_sub = p_mediawiki.add_subparsers(dest="mediawiki_command", required=True)
    p_mediawikitocsv = p_mediawiki_sub.add_parser(
        "to-csv", help="export a folder of mediawiki files to CSV + manifest")
    p_mediawikitocsv.add_argument("--src", required=True, help="source folder")
    p_mediawikitocsv.add_argument("--out", required=True, help="output csv file")
    p_gemtext = sub.add_parser("gemtext", help="gemtext files (real export)")
    p_gemtext_sub = p_gemtext.add_subparsers(dest="gemtext_command", required=True)
    p_gemtexttocsv = p_gemtext_sub.add_parser(
        "to-csv", help="export a folder of gemtext files to CSV + manifest")
    p_gemtexttocsv.add_argument("--src", required=True, help="source folder")
    p_gemtexttocsv.add_argument("--out", required=True, help="output csv file")
    p_typst = sub.add_parser("typst", help="typst files (real export)")
    p_typst_sub = p_typst.add_subparsers(dest="typst_command", required=True)
    p_typsttocsv = p_typst_sub.add_parser(
        "to-csv", help="export a folder of typst files to CSV + manifest")
    p_typsttocsv.add_argument("--src", required=True, help="source folder")
    p_typsttocsv.add_argument("--out", required=True, help="output csv file")
    p_fountain = sub.add_parser("fountain", help="fountain files (real export)")
    p_fountain_sub = p_fountain.add_subparsers(dest="fountain_command", required=True)
    p_fountaintocsv = p_fountain_sub.add_parser(
        "to-csv", help="export a folder of fountain files to CSV + manifest")
    p_fountaintocsv.add_argument("--src", required=True, help="source folder")
    p_fountaintocsv.add_argument("--out", required=True, help="output csv file")
    p_fdx = sub.add_parser("fdx", help="fdx files (real export)")
    p_fdx_sub = p_fdx.add_subparsers(dest="fdx_command", required=True)
    p_fdxtocsv = p_fdx_sub.add_parser(
        "to-csv", help="export a folder of fdx files to CSV + manifest")
    p_fdxtocsv.add_argument("--src", required=True, help="source folder")
    p_fdxtocsv.add_argument("--out", required=True, help="output csv file")
    p_ipynb = sub.add_parser("ipynb", help="ipynb files (real export)")
    p_ipynb_sub = p_ipynb.add_subparsers(dest="ipynb_command", required=True)
    p_ipynbtcsv = p_ipynb_sub.add_parser(
        "to-csv", help="export a folder of ipynb files to CSV + manifest")
    p_ipynbtcsv.add_argument("--src", required=True, help="source folder")
    p_ipynbtcsv.add_argument("--out", required=True, help="output csv file")
    p_drawio = sub.add_parser("drawio", help="drawio files (real export)")
    p_drawio_sub = p_drawio.add_subparsers(dest="drawio_command", required=True)
    p_drawiotocsv = p_drawio_sub.add_parser(
        "to-csv", help="export a folder of drawio files to CSV + manifest")
    p_drawiotocsv.add_argument("--src", required=True, help="source folder")
    p_drawiotocsv.add_argument("--out", required=True, help="output csv file")
    p_freemind = sub.add_parser("freemind", help="freemind files (real export)")
    p_freemind_sub = p_freemind.add_subparsers(dest="freemind_command", required=True)
    p_freemindtocsv = p_freemind_sub.add_parser(
        "to-csv", help="export a folder of freemind files to CSV + manifest")
    p_freemindtocsv.add_argument("--src", required=True, help="source folder")
    p_freemindtocsv.add_argument("--out", required=True, help="output csv file")


def handle_document_command(args: argparse.Namespace) -> int:
    if getattr(args, "docs_command", None) == "convert":
        from src.documents.convert_job import convert_folder

        try:
            manifest = convert_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "docs_command", None) == "html":
        from src.documents.markdown_job import convert_markdown_folder

        try:
            manifest = convert_markdown_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "images" and getattr(args, "images_command", None) == "webp":
        from src.documents.image_job import convert_images_webp

        try:
            manifest = convert_images_webp(args.src, args.out, args.quality)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "images" and getattr(args, "images_command", None) == "resize":
        from src.documents.image_job import resize_images
        try:
            manifest = resize_images(args.src, args.out, args.max_width)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "images" and getattr(args, "images_command", None) == "contact-sheet":
        from src.documents.image_job import contact_sheet_images
        try:
            manifest = contact_sheet_images(args.src, args.out, args.cols, args.thumb)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "placed", "failed", "skipped", "cols", "rows", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "images" and getattr(args, "images_command", None) == "to-pdf":
        from src.documents.image_job import images_to_pdf
        try:
            manifest = images_to_pdf(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "pages", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "images" and getattr(args, "images_command", None) == "strip-metadata":
        from src.documents.image_job import strip_images_metadata
        try:
            manifest = strip_images_metadata(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "stripped_exif",
              "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "pdf" and getattr(args, "pdf_command", None) == "merge":
        from src.documents.pdf_job import merge_pdfs

        try:
            manifest = merge_pdfs(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "merged", "failed", "skipped", "total_pages", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "pdf" and getattr(args, "pdf_command", None) == "split":
        from src.documents.pdf_job import split_pdfs

        try:
            manifest = split_pdfs(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "split", "failed", "skipped", "total_pages", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "pdf" and getattr(args, "pdf_command", None) == "extract":
        from src.documents.pdf_job import extract_pdfs_text

        try:
            manifest = extract_pdfs_text(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "extracted", "failed", "skipped", "total_pages",
              "total_chars", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "sheets" and getattr(args, "sheets_command", None) == "merge":
        from src.documents.sheets_job import merge_sheets

        try:
            manifest = merge_sheets(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "merged", "failed", "skipped", "total_rows", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "sheets" and getattr(args, "sheets_command", None) == "to-csv":
        from src.documents.sheets_job import export_sheets_csv

        try:
            manifest = export_sheets_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "exported_sheets", "failed", "skipped",
              "total_rows", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "qr" and getattr(args, "qr_command", None) == "batch":
        from src.documents.qr_job import batch_qr

        try:
            manifest = batch_qr(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "generated", "failed", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "archive" and getattr(args, "archive_command", None) == "zip":
        from src.documents.archive_job import zip_folder

        try:
            manifest = zip_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "archived", "failed", "output", "output_sha256")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "archive" and getattr(args, "archive_command", None) == "unzip":
        from src.documents.archive_job import unzip_archive

        try:
            manifest = unzip_archive(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "extracted", "blocked", "failed", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "files" and getattr(args, "files_command", None) == "duplicates":
        from src.documents.duplicates_job import scan_duplicates

        try:
            manifest = scan_duplicates(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "scanned", "failed", "duplicate_groups",
              "duplicate_files", "reclaimable_bytes", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "contacts" and getattr(args, "contacts_command", None) == "to-csv":
        from src.documents.contacts_job import export_contacts_csv

        try:
            manifest = export_contacts_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "contacts", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "contacts" and getattr(args, "contacts_command", None) == "merge":
        from src.documents.contacts_merge_job import merge_contacts

        try:
            manifest = merge_contacts(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "contacts", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "calendar" and getattr(args, "calendar_command", None) == "to-csv":
        from src.documents.calendar_job import export_calendar_csv

        try:
            manifest = export_calendar_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "events", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "calendar" and getattr(args, "calendar_command", None) == "merge":
        from src.documents.calendar_merge_job import merge_calendars

        try:
            manifest = merge_calendars(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "events", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "mail" and getattr(args, "mail_command", None) == "to-csv":
        from src.documents.mail_job import export_mail_csv

        try:
            manifest = export_mail_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "messages", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "json" and getattr(args, "json_command", None) == "to-csv":
        from src.documents.json_job import export_json_csv

        try:
            manifest = export_json_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "records", "failed", "failed_lines",
              "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "text" and getattr(args, "text_command", None) == "merge":
        from src.documents.text_job import merge_texts

        try:
            manifest = merge_texts(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "merged", "failed", "skipped", "total_chars", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "yaml" and getattr(args, "yaml_command", None) == "to-json":
        from src.documents.yaml_job import convert_yaml_folder
        try:
            manifest = convert_yaml_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "xml" and getattr(args, "xml_command", None) == "to-json":
        from src.documents.xml_job import convert_xml_folder
        try:
            manifest = convert_xml_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ini" and getattr(args, "ini_command", None) == "to-json":
        from src.documents.ini_job import convert_ini_folder
        try:
            manifest = convert_ini_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "csv" and getattr(args, "csv_command", None) == "to-json":
        from src.documents.csv_job import convert_csv_folder
        try:
            manifest = convert_csv_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "toml" and getattr(args, "toml_command", None) == "to-json":
        from src.documents.toml_job import convert_toml_folder
        try:
            manifest = convert_toml_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "sqlite" and getattr(args, "sqlite_command", None) == "to-csv":
        from src.documents.sqlite_job import export_sqlite_csv
        try:
            manifest = export_sqlite_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "feeds" and getattr(args, "feeds_command", None) == "to-csv":
        from src.documents.feeds_job import export_feeds_csv
        try:
            manifest = export_feeds_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "subtitles" and getattr(args, "subtitles_command", None) == "to-csv":
        from src.documents.subtitles_job import export_subtitles_csv
        try:
            manifest = export_subtitles_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "cues", "comments", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "gpx" and getattr(args, "gpx_command", None) == "to-csv":
        from src.documents.gpx_job import export_gpx_csv
        try:
            manifest = export_gpx_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "points", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "geojson" and getattr(args, "geojson_command", None) == "to-csv":
        from src.documents.geojson_job import export_geojson_csv
        try:
            manifest = export_geojson_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "features", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "har" and getattr(args, "har_command", None) == "to-csv":
        from src.documents.har_job import export_har_csv
        try:
            manifest = export_har_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "opml" and getattr(args, "opml_command", None) == "to-csv":
        from src.documents.opml_job import export_opml_csv
        try:
            manifest = export_opml_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "outlines", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "mbox" and getattr(args, "mbox_command", None) == "to-csv":
        from src.documents.mbox_job import export_mbox_csv
        try:
            manifest = export_mbox_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "messages", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "tsv" and getattr(args, "tsv_command", None) == "to-csv":
        from src.documents.tsv_job import export_tsv_csv
        try:
            manifest = export_tsv_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "rows", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "epub" and getattr(args, "epub_command", None) == "to-csv":
        from src.documents.epub_job import export_epub_csv
        try:
            manifest = export_epub_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "books", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "wav" and getattr(args, "wav_command", None) == "to-csv":
        from src.documents.wav_job import export_wav_csv
        try:
            manifest = export_wav_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "tracks", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "tar" and getattr(args, "tar_command", None) == "to-csv":
        from src.documents.tar_job import export_tar_csv
        try:
            manifest = export_tar_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "members", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "zip" and getattr(args, "zip_command", None) == "to-csv":
        from src.documents.zip_job import export_zip_csv
        try:
            manifest = export_zip_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "members", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "cert" and getattr(args, "cert_command", None) == "to-csv":
        from src.documents.cert_job import export_cert_csv
        try:
            manifest = export_cert_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "certificates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "shortcut" and getattr(args, "shortcut_command", None) == "to-csv":
        from src.documents.shortcut_job import export_shortcut_csv
        try:
            manifest = export_shortcut_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "shortcuts", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "env" and getattr(args, "env_command", None) == "to-csv":
        from src.documents.env_job import export_env_keys_csv
        try:
            manifest = export_env_keys_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "keys", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "desktop" and getattr(args, "desktop_command", None) == "to-csv":
        from src.documents.desktop_job import export_desktop_csv
        try:
            manifest = export_desktop_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "reg" and getattr(args, "reg_command", None) == "to-csv":
        from src.documents.reg_job import export_reg_csv
        try:
            manifest = export_reg_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "service" and getattr(args, "service_command", None) == "to-csv":
        from src.documents.service_job import export_service_csv
        try:
            manifest = export_service_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "cron" and getattr(args, "cron_command", None) == "to-csv":
        from src.documents.cron_job import export_cron_csv
        try:
            manifest = export_cron_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "hosts" and getattr(args, "hosts_command", None) == "to-csv":
        from src.documents.hosts_job import export_hosts_csv
        try:
            manifest = export_hosts_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "patch" and getattr(args, "patch_command", None) == "to-csv":
        from src.documents.patch_job import export_patch_csv
        try:
            manifest = export_patch_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "log" and getattr(args, "log_command", None) == "to-csv":
        from src.documents.log_job import export_log_csv
        try:
            manifest = export_log_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "torrent" and getattr(args, "torrent_command", None) == "to-csv":
        from src.documents.torrent_job import export_torrent_csv
        try:
            manifest = export_torrent_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "cue" and getattr(args, "cue_command", None) == "to-csv":
        from src.documents.cue_job import export_cue_csv
        try:
            manifest = export_cue_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "m3u" and getattr(args, "m3u_command", None) == "to-csv":
        from src.documents.m3u_job import export_m3u_csv
        try:
            manifest = export_m3u_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "kml" and getattr(args, "kml_command", None) == "to-csv":
        from src.documents.kml_job import export_kml_csv
        try:
            manifest = export_kml_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "xmp" and getattr(args, "xmp_command", None) == "to-csv":
        from src.documents.xmp_job import export_xmp_csv
        try:
            manifest = export_xmp_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "osm" and getattr(args, "osm_command", None) == "to-csv":
        from src.documents.osm_job import export_osm_csv
        try:
            manifest = export_osm_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "tmx" and getattr(args, "tmx_command", None) == "to-csv":
        from src.documents.tmx_job import export_tmx_csv
        try:
            manifest = export_tmx_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "dae" and getattr(args, "dae_command", None) == "to-csv":
        from src.documents.dae_job import export_dae_csv
        try:
            manifest = export_dae_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "gltf" and getattr(args, "gltf_command", None) == "to-csv":
        from src.documents.gltf_job import export_gltf_csv
        try:
            manifest = export_gltf_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "obj" and getattr(args, "obj_command", None) == "to-csv":
        from src.documents.obj_job import export_obj_csv
        try:
            manifest = export_obj_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "stl" and getattr(args, "stl_command", None) == "to-csv":
        from src.documents.stl_job import export_stl_csv
        try:
            manifest = export_stl_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "dxf" and getattr(args, "dxf_command", None) == "to-csv":
        from src.documents.dxf_job import export_dxf_csv
        try:
            manifest = export_dxf_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "step" and getattr(args, "step_command", None) == "to-csv":
        from src.documents.step_job import export_step_csv
        try:
            manifest = export_step_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "iges" and getattr(args, "iges_command", None) == "to-csv":
        from src.documents.iges_job import export_iges_csv
        try:
            manifest = export_iges_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ris" and getattr(args, "ris_command", None) == "to-csv":
        from src.documents.ris_job import export_ris_csv
        try:
            manifest = export_ris_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ciw" and getattr(args, "ciw_command", None) == "to-csv":
        from src.documents.ciw_job import export_ciw_csv
        try:
            manifest = export_ciw_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ged" and getattr(args, "ged_command", None) == "to-csv":
        from src.documents.ged_job import export_ged_csv
        try:
            manifest = export_ged_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "lrc" and getattr(args, "lrc_command", None) == "to-csv":
        from src.documents.lrc_job import export_lrc_csv
        try:
            manifest = export_lrc_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "tex" and getattr(args, "tex_command", None) == "to-csv":
        from src.documents.tex_job import export_tex_csv
        try:
            manifest = export_tex_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "adoc" and getattr(args, "adoc_command", None) == "to-csv":
        from src.documents.adoc_job import export_adoc_csv
        try:
            manifest = export_adoc_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "orgmode" and getattr(args, "orgmode_command", None) == "to-csv":
        from src.documents.org_job import export_org_csv
        try:
            manifest = export_org_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "typst" and getattr(args, "typst_command", None) == "to-csv":
        from src.documents.typst_job import export_typst_csv
        try:
            manifest = export_typst_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "fdx" and getattr(args, "fdx_command", None) == "to-csv":
        from src.documents.fdx_job import export_fdx_csv
        try:
            manifest = export_fdx_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "freemind" and getattr(args, "freemind_command", None) == "to-csv":
        from src.documents.freemind_job import export_freemind_csv
        try:
            manifest = export_freemind_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "drawio" and getattr(args, "drawio_command", None) == "to-csv":
        from src.documents.drawio_job import export_drawio_csv
        try:
            manifest = export_drawio_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ipynb" and getattr(args, "ipynb_command", None) == "to-csv":
        from src.documents.ipynb_job import export_ipynb_csv
        try:
            manifest = export_ipynb_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "fountain" and getattr(args, "fountain_command", None) == "to-csv":
        from src.documents.fountain_job import export_fountain_csv
        try:
            manifest = export_fountain_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "gemtext" and getattr(args, "gemtext_command", None) == "to-csv":
        from src.documents.gemtext_job import export_gemtext_csv
        try:
            manifest = export_gemtext_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "mediawiki" and getattr(args, "mediawiki_command", None) == "to-csv":
        from src.documents.mediawiki_job import export_mediawiki_csv
        try:
            manifest = export_mediawiki_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "creole" and getattr(args, "creole_command", None) == "to-csv":
        from src.documents.creole_job import export_creole_csv
        try:
            manifest = export_creole_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "pod" and getattr(args, "pod_command", None) == "to-csv":
        from src.documents.pod_job import export_pod_csv
        try:
            manifest = export_pod_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "textile" and getattr(args, "textile_command", None) == "to-csv":
        from src.documents.textile_job import export_textile_csv
        try:
            manifest = export_textile_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "rst" and getattr(args, "rst_command", None) == "to-csv":
        from src.documents.rst_job import export_rst_csv
        try:
            manifest = export_rst_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "nbib" and getattr(args, "nbib_command", None) == "to-csv":
        from src.documents.nbib_job import export_nbib_csv
        try:
            manifest = export_nbib_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "enw" and getattr(args, "enw_command", None) == "to-csv":
        from src.documents.enw_job import export_enw_csv
        try:
            manifest = export_enw_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "bib" and getattr(args, "bib_command", None) == "to-csv":
        from src.documents.bib_job import export_bib_csv
        try:
            manifest = export_bib_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "wrl" and getattr(args, "wrl_command", None) == "to-csv":
        from src.documents.wrl_job import export_wrl_csv
        try:
            manifest = export_wrl_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "x3d" and getattr(args, "x3d_command", None) == "to-csv":
        from src.documents.x3d_job import export_x3d_csv
        try:
            manifest = export_x3d_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "off" and getattr(args, "off_command", None) == "to-csv":
        from src.documents.off_job import export_off_csv
        try:
            manifest = export_off_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "ply" and getattr(args, "ply_command", None) == "to-csv":
        from src.documents.ply_job import export_ply_csv
        try:
            manifest = export_ply_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "fb2" and getattr(args, "fb2_command", None) == "to-csv":
        from src.documents.fb2_job import export_fb2_csv
        try:
            manifest = export_fb2_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "xspf" and getattr(args, "xspf_command", None) == "to-csv":
        from src.documents.xspf_job import export_xspf_csv
        try:
            manifest = export_xspf_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "musicxml" and getattr(args, "musicxml_command", None) == "to-csv":
        from src.documents.musicxml_job import export_musicxml_csv
        try:
            manifest = export_musicxml_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "tcx" and getattr(args, "tcx_command", None) == "to-csv":
        from src.documents.tcx_job import export_tcx_csv
        try:
            manifest = export_tcx_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "svg" and getattr(args, "svg_command", None) == "to-csv":
        from src.documents.svg_job import export_svg_csv
        try:
            manifest = export_svg_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "entries_count", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "plist" and getattr(args, "plist_command", None) == "to-json":
        from src.documents.plist_job import convert_plist_folder
        try:
            manifest = convert_plist_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    if getattr(args, "command", None) == "bookmarks" and getattr(args, "bookmarks_command", None) == "to-csv":
        from src.documents.bookmarks_job import export_bookmarks_csv
        try:
            manifest = export_bookmarks_csv(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "bookmarks", "duplicates", "failed", "skipped", "output")},
            ensure_ascii=False,
        ))
        return 0
    return 1
