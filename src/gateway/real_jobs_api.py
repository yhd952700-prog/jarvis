"""Real-jobs backend API for the workbench frontend (closure batch 1).

67 daily jobs already run via CLI (``src.documents.*_job``). This router is
the backend surface the frontend entry will call: a catalog that honestly
marks which jobs are API-connected, and a run endpoint for the first batch
of common jobs; closure next3-next22 + wiring100/wiring103/wiring104 connect remaining batches (98 total, 0 pending). Frontend entry landed b357 (tools view panel, desktop+mobile mounts,
catalog-driven list, shared src/out fields, per-job run button);
real backend cutover is still owed before Hughes can run it live. Unconnected jobs return 501, never fake.

Auth: mounted in gateway main with ``Depends(_require_human)`` at the
include_router layer, same gate as other owner surfaces. Jobs themselves
enforce out-not-inside-src, caps, and never-export-secrets rules.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/real-jobs", tags=["real-jobs"])

# (id, cli, title, src_kind, out_kind)
_CATALOG = [
    ("docs-convert", "docs convert", "文档批量转 Markdown", "folder", "folder"),
    ("docs-html", "docs html", "Markdown 批量转 HTML", "folder", "folder"),
    ("images-webp", "images webp", "图片批量转 WebP", "folder", "folder"),
    ("images-resize", "images resize", "图片批量缩放", "folder", "folder"),
    ("images-contact-sheet", "images contact-sheet", "图片拼预览图", "folder", "file"),
    ("images-to-pdf", "images to-pdf", "图片合成 PDF", "folder", "file"),
    ("images-strip-metadata", "images strip-metadata", "图片去隐私元数据", "folder", "folder"),
    ("pdf-merge", "pdf merge", "PDF 合并", "folder", "file"),
    ("pdf-split", "pdf split", "PDF 按页拆分", "folder", "folder"),
    ("pdf-extract", "pdf extract", "PDF 提取文字", "folder", "folder"),
    ("sheets-merge", "sheets merge", "表格合并成工作簿", "folder", "file"),
    ("sheets-to-csv", "sheets to-csv", "表格逐表导出 CSV", "folder", "folder"),
    ("qr-batch", "qr batch", "名单批量生成二维码", "file", "folder"),
    ("archive-zip", "archive zip", "文件夹打包 ZIP", "folder", "file"),
    ("archive-unzip", "archive unzip", "ZIP 安全解压", "file", "folder"),
    ("files-duplicates", "files duplicates", "重复文件扫描", "folder", "file"),
    ("contacts-to-csv", "contacts to-csv", "通讯录导出 CSV", "folder", "file"),
    ("contacts-merge", "contacts merge", "通讯录合并", "folder", "file"),
    ("calendar-to-csv", "calendar to-csv", "日历导出 CSV", "folder", "file"),
    ("calendar-merge", "calendar merge", "日历合并", "folder", "file"),
    ("mail-to-csv", "mail to-csv", "邮件清单导出 CSV", "folder", "file"),
    ("plist-to-json", "plist to-json", "plist 转 JSON", "folder", "folder"),
    ("json-to-csv", "json to-csv", "JSON 记录导出 CSV", "folder", "file"),
    ("yaml-to-json", "yaml to-json", "YAML 转 JSON", "folder", "folder"),
    ("toml-to-json", "toml to-json", "TOML 转 JSON", "folder", "folder"),
    ("text-merge", "text merge", "笔记合并成一篇", "folder", "file"),
    ("xml-to-json", "xml to-json", "XML 转 JSON", "folder", "folder"),
    ("ini-to-json", "ini to-json", "INI 转 JSON", "folder", "folder"),
    ("csv-to-json", "csv to-json", "CSV 转 JSON", "folder", "folder"),
    ("sqlite-to-csv", "sqlite to-csv", "SQLite 逐表导出 CSV", "folder", "folder"),
    ("bookmarks-to-csv", "bookmarks to-csv", "浏览器书签导出 CSV", "folder", "file"),
    ("feeds-to-csv", "feeds to-csv", "订阅源清单导出 CSV", "folder", "file"),
    ("subtitles-to-csv", "subtitles to-csv", "字幕导出 CSV", "folder", "file"),
    ("gpx-to-csv", "gpx to-csv", "轨迹点导出 CSV", "folder", "file"),
    ("geojson-to-csv", "geojson to-csv", "GeoJSON 导出 CSV", "folder", "file"),
    ("har-to-csv", "har to-csv", "网络抓包清单导出 CSV", "folder", "file"),
    ("opml-to-csv", "opml to-csv", "订阅大纲导出 CSV", "folder", "file"),
    ("mbox-to-csv", "mbox to-csv", "邮箱归档清单导出 CSV", "folder", "file"),
    ("tsv-to-csv", "tsv to-csv", "TSV 合并成 CSV", "folder", "file"),
    ("epub-to-csv", "epub to-csv", "电子书清单导出 CSV", "folder", "file"),
    ("wav-to-csv", "wav to-csv", "音频清单导出 CSV", "folder", "file"),
    ("tar-to-csv", "tar to-csv", "tar 成员清单导出 CSV", "folder", "file"),
    ("zip-to-csv", "zip to-csv", "ZIP 成员清单导出 CSV", "folder", "file"),
    ("cert-to-csv", "cert to-csv", "证书清单导出 CSV", "folder", "file"),
    ("shortcut-to-csv", "shortcut to-csv", "网址快捷方式导出 CSV", "folder", "file"),
    ("env-to-csv", "env to-csv", "环境变量键清单导出 CSV", "folder", "file"),
    ("desktop-to-csv", "desktop to-csv", "桌面启动器清单导出 CSV", "folder", "file"),
    ("reg-to-csv", "reg to-csv", "注册表清单导出 CSV", "folder", "file"),
    ("service-to-csv", "service to-csv", "系统服务清单导出 CSV", "folder", "file"),
    ("cron-to-csv", "cron to-csv", "定时任务清单导出 CSV", "folder", "file"),
    ("hosts-to-csv", "hosts to-csv", "主机地址清单导出 CSV", "folder", "file"),
    ("patch-to-csv", "patch to-csv", "补丁清单导出 CSV", "folder", "file"),
    ("log-to-csv", "log to-csv", "日志清单导出 CSV", "folder", "file"),
    ("torrent-to-csv", "torrent to-csv", "种子清单导出 CSV", "folder", "file"),
    ("cue-to-csv", "cue to-csv", "cue 清单导出 CSV", "folder", "file"),
    ("m3u-to-csv", "m3u to-csv", "播放清单导出 CSV", "folder", "file"),
    ("kml-to-csv", "kml to-csv", "地图清单导出 CSV", "folder", "file"),
    ("svg-to-csv", "svg to-csv", "SVG 图片清单导出 CSV", "folder", "file"),
    ("tcx-to-csv", "tcx to-csv", "运动记录清单导出 CSV", "folder", "file"),
    ("musicxml-to-csv", "musicxml to-csv", "乐谱清单导出 CSV", "folder", "file"),
    ("xspf-to-csv", "xspf to-csv", "播放列表清单导出 CSV", "folder", "file"),
    ("xmp-to-csv", "xmp to-csv", "照片元数据边车清单导出 CSV", "folder", "file"),
    ("fb2-to-csv", "fb2 to-csv", "电子书清单导出 CSV", "folder", "file"),
    ("osm-to-csv", "osm to-csv", "地图文件清单导出 CSV", "folder", "file"),
    ("tmx-to-csv", "tmx to-csv", "Tiled 地图清单导出 CSV", "folder", "file"),
    ("dae-to-csv", "dae to-csv", "COLLADA 3D 清单导出 CSV", "folder", "file"),
    ("gltf-to-csv", "gltf to-csv", "glTF 3D 清单导出 CSV", "folder", "file"),
    ("obj-to-csv", "obj to-csv", "Wavefront OBJ 3D 清单导出 CSV", "folder", "file"),
    ("stl-to-csv", "stl to-csv", "STL 3D 网格清单导出 CSV", "folder", "file"),
    ("ply-to-csv", "ply to-csv", "PLY 多边形清单导出 CSV", "folder", "file"),
    ("dxf-to-csv", "dxf to-csv", "DXF CAD 图纸清单导出 CSV", "folder", "file"),
    ("step-to-csv", "step to-csv", "STEP CAD 交换清单导出 CSV", "folder", "file"),
    ("iges-to-csv", "iges to-csv", "IGES CAD 交换清单导出 CSV", "folder", "file"),
    ("off-to-csv", "off to-csv", "OFF 3D 网格清单导出 CSV", "folder", "file"),
    ("x3d-to-csv", "x3d to-csv", "X3D 3D 场景清单导出 CSV", "folder", "file"),
    ("wrl-to-csv", "wrl to-csv", "VRML 3D 场景清单导出 CSV", "folder", "file"),
    ("bib-to-csv", "bib to-csv", "BibTeX 文献清单导出 CSV", "folder", "file"),
    ("ris-to-csv", "ris to-csv", "RIS 文献清单导出 CSV", "folder", "file"),
    ("enw-to-csv", "enw to-csv", "EndNote 文献清单导出 CSV", "folder", "file"),
    ("nbib-to-csv", "nbib to-csv", "PubMed 文献清单导出 CSV", "folder", "file"),
    ("ciw-to-csv", "ciw to-csv", "EndNote 导入文献清单导出 CSV", "folder", "file"),
    ("ged-to-csv", "ged to-csv", "GEDCOM 家谱清单导出 CSV", "folder", "file"),
    ("lrc-to-csv", "lrc to-csv", "LRC 歌词清单导出 CSV", "folder", "file"),
    ("tex-to-csv", "tex to-csv", "LaTeX 文稿清单导出 CSV", "folder", "file"),
    ("adoc-to-csv", "adoc to-csv", "AsciiDoc 文稿清单导出 CSV", "folder", "file"),
    ("rst-to-csv", "rst to-csv", "reStructuredText 文稿清单导出 CSV", "folder", "file"),
    ("org-to-csv", "orgmode to-csv", "Org-mode 文稿清单导出 CSV", "folder", "file"),
    ("textile-to-csv", "textile to-csv", "Textile 文稿清单导出 CSV", "folder", "file"),
    ("pod-to-csv", "pod to-csv", "Perl POD 文稿清单导出 CSV", "folder", "file"),
    ("creole-to-csv", "creole to-csv", "WikiCreole 文稿清单导出 CSV", "folder", "file"),
    ("mediawiki-to-csv", "mediawiki to-csv", "MediaWiki 文稿清单导出 CSV", "folder", "file"),
    ("gemtext-to-csv", "gemtext to-csv", "Gemtext 文稿清单导出 CSV", "folder", "file"),
    ("typst-to-csv", "typst to-csv", "Typst 文稿清单导出 CSV", "folder", "file"),
    ("fountain-to-csv", "fountain to-csv", "Fountain 剧本清单导出 CSV", "folder", "file"),
    ("fdx-to-csv", "fdx to-csv", "Final Draft 剧本清单导出 CSV", "folder", "file"),
    ("ipynb-to-csv", "ipynb to-csv", "Jupyter 笔记本清单导出 CSV", "folder", "file"),
    ("drawio-to-csv", "drawio to-csv", "drawio 图表清单导出 CSV", "folder", "file"),
    ("freemind-to-csv", "freemind to-csv", "FreeMind 脑图清单导出 CSV", "folder", "file"),
]


def _run_docs_convert(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.convert_job import convert_folder

    return convert_folder(src, out)


def _run_docs_html(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.markdown_job import convert_markdown_folder

    return convert_markdown_folder(src, out)


def _run_images_webp(src: str, out: str, o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.image_job import convert_images_webp

    return convert_images_webp(src, out, _bounded(o, "quality", 85, 1, 100))


def _run_images_resize(src: str, out: str, o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.image_job import resize_images

    return resize_images(src, out, _bounded(o, "max_width", 1600, 16, 20000))


def _run_pdf_merge(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.pdf_job import merge_pdfs

    return merge_pdfs(src, out)


def _run_pdf_extract(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.pdf_job import extract_pdfs_text

    return extract_pdfs_text(src, out)


def _run_sheets_merge(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.sheets_job import merge_sheets

    return merge_sheets(src, out)


def _run_qr_batch(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.qr_job import batch_qr

    return batch_qr(src, out)


def _run_archive_zip(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.archive_job import zip_folder

    return zip_folder(src, out)


def _run_archive_unzip(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.archive_job import unzip_archive

    return unzip_archive(src, out)


def _run_files_duplicates(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.duplicates_job import scan_duplicates

    return scan_duplicates(src, out)


def _run_text_merge(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.text_job import merge_texts

    return merge_texts(src, out)


def _run_images_contact_sheet(src: str, out: str, o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.image_job import contact_sheet_images

    return contact_sheet_images(src, out, _bounded(o, "cols", 4, 1, 12))


def _run_images_to_pdf(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.image_job import images_to_pdf

    return images_to_pdf(src, out)


def _run_images_strip_metadata(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.image_job import strip_images_metadata

    return strip_images_metadata(src, out)


def _run_pdf_split(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.pdf_job import split_pdfs

    return split_pdfs(src, out)


def _run_sheets_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.sheets_job import export_sheets_csv

    return export_sheets_csv(src, out)


def _run_contacts_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.contacts_job import export_contacts_csv

    return export_contacts_csv(src, out)


def _run_contacts_merge(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.contacts_merge_job import merge_contacts

    return merge_contacts(src, out)


def _run_calendar_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.calendar_job import export_calendar_csv

    return export_calendar_csv(src, out)


def _run_calendar_merge(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.calendar_merge_job import merge_calendars

    return merge_calendars(src, out)


def _run_mail_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.mail_job import export_mail_csv

    return export_mail_csv(src, out)


def _run_plist_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.plist_job import convert_plist_folder

    return convert_plist_folder(src, out)


def _run_json_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.json_job import export_json_csv

    return export_json_csv(src, out)


def _run_yaml_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.yaml_job import convert_yaml_folder

    return convert_yaml_folder(src, out)


def _run_toml_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.toml_job import convert_toml_folder

    return convert_toml_folder(src, out)


def _run_xml_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.xml_job import convert_xml_folder

    return convert_xml_folder(src, out)


def _run_ini_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ini_job import convert_ini_folder

    return convert_ini_folder(src, out)


def _run_csv_to_json(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.csv_job import convert_csv_folder

    return convert_csv_folder(src, out)


def _run_sqlite_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.sqlite_job import export_sqlite_csv

    return export_sqlite_csv(src, out)


def _run_bookmarks_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.bookmarks_job import export_bookmarks_csv

    return export_bookmarks_csv(src, out)


def _run_feeds_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.feeds_job import export_feeds_csv

    return export_feeds_csv(src, out)


def _run_subtitles_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.subtitles_job import export_subtitles_csv

    return export_subtitles_csv(src, out)


def _run_gpx_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.gpx_job import export_gpx_csv

    return export_gpx_csv(src, out)


def _run_geojson_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.geojson_job import export_geojson_csv

    return export_geojson_csv(src, out)


def _run_har_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.har_job import export_har_csv

    return export_har_csv(src, out)


def _run_opml_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.opml_job import export_opml_csv

    return export_opml_csv(src, out)


def _run_mbox_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.mbox_job import export_mbox_csv

    return export_mbox_csv(src, out)


def _run_tsv_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.tsv_job import export_tsv_csv

    return export_tsv_csv(src, out)


def _run_epub_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.epub_job import export_epub_csv

    return export_epub_csv(src, out)


def _run_wav_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.wav_job import export_wav_csv

    return export_wav_csv(src, out)


def _run_tar_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.tar_job import export_tar_csv

    return export_tar_csv(src, out)


def _run_zip_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.zip_job import export_zip_csv

    return export_zip_csv(src, out)


def _run_cert_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.cert_job import export_cert_csv

    return export_cert_csv(src, out)


def _run_shortcut_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.shortcut_job import export_shortcut_csv

    return export_shortcut_csv(src, out)


def _run_env_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.env_job import export_env_keys_csv

    return export_env_keys_csv(src, out)


def _run_desktop_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.desktop_job import export_desktop_csv

    return export_desktop_csv(src, out)


def _run_reg_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.reg_job import export_reg_csv

    return export_reg_csv(src, out)


def _run_service_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.service_job import export_service_csv

    return export_service_csv(src, out)


def _run_cron_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.cron_job import export_cron_csv

    return export_cron_csv(src, out)


def _run_hosts_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.hosts_job import export_hosts_csv

    return export_hosts_csv(src, out)


def _run_patch_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.patch_job import export_patch_csv

    return export_patch_csv(src, out)


def _run_log_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.log_job import export_log_csv

    return export_log_csv(src, out)


def _run_torrent_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.torrent_job import export_torrent_csv

    return export_torrent_csv(src, out)


def _run_cue_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.cue_job import export_cue_csv

    return export_cue_csv(src, out)


def _run_m3u_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.m3u_job import export_m3u_csv

    return export_m3u_csv(src, out)


def _run_kml_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.kml_job import export_kml_csv

    return export_kml_csv(src, out)


def _run_svg_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.svg_job import export_svg_csv

    return export_svg_csv(src, out)


def _run_tcx_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.tcx_job import export_tcx_csv

    return export_tcx_csv(src, out)


def _run_musicxml_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.musicxml_job import export_musicxml_csv

    return export_musicxml_csv(src, out)


def _run_xspf_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.xspf_job import export_xspf_csv

    return export_xspf_csv(src, out)


def _run_xmp_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.xmp_job import export_xmp_csv

    return export_xmp_csv(src, out)


def _run_fb2_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.fb2_job import export_fb2_csv

    return export_fb2_csv(src, out)


def _run_osm_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.osm_job import export_osm_csv

    return export_osm_csv(src, out)


def _run_tmx_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.tmx_job import export_tmx_csv

    return export_tmx_csv(src, out)


def _run_dae_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.dae_job import export_dae_csv

    return export_dae_csv(src, out)


def _run_gltf_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.gltf_job import export_gltf_csv

    return export_gltf_csv(src, out)


def _run_obj_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.obj_job import export_obj_csv

    return export_obj_csv(src, out)


def _run_stl_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.stl_job import export_stl_csv

    return export_stl_csv(src, out)


def _run_ply_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ply_job import export_ply_csv

    return export_ply_csv(src, out)


def _run_dxf_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.dxf_job import export_dxf_csv

    return export_dxf_csv(src, out)


def _run_step_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.step_job import export_step_csv

    return export_step_csv(src, out)


def _run_iges_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.iges_job import export_iges_csv

    return export_iges_csv(src, out)


def _run_off_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.off_job import export_off_csv

    return export_off_csv(src, out)


def _run_x3d_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.x3d_job import export_x3d_csv

    return export_x3d_csv(src, out)


def _run_wrl_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.wrl_job import export_wrl_csv

    return export_wrl_csv(src, out)


def _run_bib_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.bib_job import export_bib_csv

    return export_bib_csv(src, out)


def _run_ris_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ris_job import export_ris_csv

    return export_ris_csv(src, out)


def _run_enw_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.enw_job import export_enw_csv

    return export_enw_csv(src, out)


def _run_nbib_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.nbib_job import export_nbib_csv

    return export_nbib_csv(src, out)


def _run_ciw_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ciw_job import export_ciw_csv

    return export_ciw_csv(src, out)


def _run_ged_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ged_job import export_ged_csv

    return export_ged_csv(src, out)


def _run_lrc_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.lrc_job import export_lrc_csv

    return export_lrc_csv(src, out)


def _run_tex_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.tex_job import export_tex_csv

    return export_tex_csv(src, out)


def _run_adoc_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.adoc_job import export_adoc_csv

    return export_adoc_csv(src, out)


def _run_rst_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.rst_job import export_rst_csv

    return export_rst_csv(src, out)


def _run_org_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.org_job import export_org_csv

    return export_org_csv(src, out)


def _run_textile_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.textile_job import export_textile_csv

    return export_textile_csv(src, out)


def _run_pod_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.pod_job import export_pod_csv

    return export_pod_csv(src, out)


def _run_creole_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.creole_job import export_creole_csv

    return export_creole_csv(src, out)


def _run_mediawiki_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.mediawiki_job import export_mediawiki_csv

    return export_mediawiki_csv(src, out)


def _run_typst_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.typst_job import export_typst_csv

    return export_typst_csv(src, out)


def _run_fdx_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.fdx_job import export_fdx_csv

    return export_fdx_csv(src, out)


def _run_ipynb_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.ipynb_job import export_ipynb_csv

    return export_ipynb_csv(src, out)


def _run_drawio_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.drawio_job import export_drawio_csv

    return export_drawio_csv(src, out)


def _run_freemind_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.freemind_job import export_freemind_csv

    return export_freemind_csv(src, out)


def _run_fountain_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.fountain_job import export_fountain_csv

    return export_fountain_csv(src, out)


def _run_gemtext_to_csv(src: str, out: str, _o: Dict[str, Any]) -> Dict[str, Any]:
    from src.documents.gemtext_job import export_gemtext_csv

    return export_gemtext_csv(src, out)


_RUNNERS: Dict[str, Callable[[str, str, Dict[str, Any]], Dict[str, Any]]] = {
    "docs-convert": _run_docs_convert,
    "docs-html": _run_docs_html,
    "images-webp": _run_images_webp,
    "images-resize": _run_images_resize,
    "pdf-merge": _run_pdf_merge,
    "pdf-extract": _run_pdf_extract,
    "sheets-merge": _run_sheets_merge,
    "qr-batch": _run_qr_batch,
    "archive-zip": _run_archive_zip,
    "archive-unzip": _run_archive_unzip,
    "files-duplicates": _run_files_duplicates,
    "text-merge": _run_text_merge,
    "images-contact-sheet": _run_images_contact_sheet,
    "images-to-pdf": _run_images_to_pdf,
    "images-strip-metadata": _run_images_strip_metadata,
    "pdf-split": _run_pdf_split,
    "sheets-to-csv": _run_sheets_to_csv,
    "contacts-to-csv": _run_contacts_to_csv,
    "contacts-merge": _run_contacts_merge,
    "calendar-to-csv": _run_calendar_to_csv,
    "calendar-merge": _run_calendar_merge,
    "mail-to-csv": _run_mail_to_csv,
    "plist-to-json": _run_plist_to_json,
    "json-to-csv": _run_json_to_csv,
    "yaml-to-json": _run_yaml_to_json,
    "toml-to-json": _run_toml_to_json,
    "xml-to-json": _run_xml_to_json,
    "ini-to-json": _run_ini_to_json,
    "csv-to-json": _run_csv_to_json,
    "sqlite-to-csv": _run_sqlite_to_csv,
    "bookmarks-to-csv": _run_bookmarks_to_csv,
    "feeds-to-csv": _run_feeds_to_csv,
    "subtitles-to-csv": _run_subtitles_to_csv,
    "gpx-to-csv": _run_gpx_to_csv,
    "geojson-to-csv": _run_geojson_to_csv,
    "har-to-csv": _run_har_to_csv,
    "opml-to-csv": _run_opml_to_csv,
    "mbox-to-csv": _run_mbox_to_csv,
    "tsv-to-csv": _run_tsv_to_csv,
    "epub-to-csv": _run_epub_to_csv,
    "wav-to-csv": _run_wav_to_csv,
    "tar-to-csv": _run_tar_to_csv,
    "zip-to-csv": _run_zip_to_csv,
    "cert-to-csv": _run_cert_to_csv,
    "shortcut-to-csv": _run_shortcut_to_csv,
    "env-to-csv": _run_env_to_csv,
    "desktop-to-csv": _run_desktop_to_csv,
    "reg-to-csv": _run_reg_to_csv,
    "service-to-csv": _run_service_to_csv,
    "cron-to-csv": _run_cron_to_csv,
    "hosts-to-csv": _run_hosts_to_csv,
    "patch-to-csv": _run_patch_to_csv,
    "log-to-csv": _run_log_to_csv,
    "torrent-to-csv": _run_torrent_to_csv,
    "cue-to-csv": _run_cue_to_csv,
    "m3u-to-csv": _run_m3u_to_csv,
    "kml-to-csv": _run_kml_to_csv,
    "svg-to-csv": _run_svg_to_csv,
    "tcx-to-csv": _run_tcx_to_csv,
    "musicxml-to-csv": _run_musicxml_to_csv,
    "xspf-to-csv": _run_xspf_to_csv,
    "xmp-to-csv": _run_xmp_to_csv,
    "fb2-to-csv": _run_fb2_to_csv,
    "osm-to-csv": _run_osm_to_csv,
    "tmx-to-csv": _run_tmx_to_csv,
    "dae-to-csv": _run_dae_to_csv,
    "gltf-to-csv": _run_gltf_to_csv,
    "obj-to-csv": _run_obj_to_csv,
    "stl-to-csv": _run_stl_to_csv,
    "ply-to-csv": _run_ply_to_csv,
    "dxf-to-csv": _run_dxf_to_csv,
    "step-to-csv": _run_step_to_csv,
    "iges-to-csv": _run_iges_to_csv,
    "off-to-csv": _run_off_to_csv,
    "x3d-to-csv": _run_x3d_to_csv,
    "wrl-to-csv": _run_wrl_to_csv,
    "bib-to-csv": _run_bib_to_csv,
    "ris-to-csv": _run_ris_to_csv,
    "enw-to-csv": _run_enw_to_csv,
    "nbib-to-csv": _run_nbib_to_csv,
    "ciw-to-csv": _run_ciw_to_csv,
    "ged-to-csv": _run_ged_to_csv,
    "lrc-to-csv": _run_lrc_to_csv,
    "tex-to-csv": _run_tex_to_csv,
    "adoc-to-csv": _run_adoc_to_csv,
    "rst-to-csv": _run_rst_to_csv,
    "org-to-csv": _run_org_to_csv,
    "textile-to-csv": _run_textile_to_csv,
    "pod-to-csv": _run_pod_to_csv,
    "creole-to-csv": _run_creole_to_csv,
    "mediawiki-to-csv": _run_mediawiki_to_csv,
    "gemtext-to-csv": _run_gemtext_to_csv,
    "typst-to-csv": _run_typst_to_csv,
    "fountain-to-csv": _run_fountain_to_csv,
    "fdx-to-csv": _run_fdx_to_csv,
    "ipynb-to-csv": _run_ipynb_to_csv,
    "drawio-to-csv": _run_drawio_to_csv,
    "freemind-to-csv": _run_freemind_to_csv,
}


def _bounded(options: Dict[str, Any], key: str, default: int, lo: int, hi: int) -> int:
    value = options.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"option {key} must be an integer")
    if not lo <= value <= hi:
        raise ValueError(f"option {key} out of range {lo}..{hi}")
    return value


# Frontend-entry contract for the beauty-line generic panel: one panel
# renders every job from catalog alone (group/labels/placeholders/
# options schema). Options mirror _bounded defaults/ranges in runners.
_ENTRY_OPTIONS: Dict[str, Any] = {
    "images-webp": [{"key": "quality", "label": "质量", "default": 85,
                     "min": 1, "max": 100}],
    "images-resize": [{"key": "max_width", "label": "最大宽度",
                       "default": 1600, "min": 16, "max": 20000}],
    "images-contact-sheet": [{"key": "cols", "label": "列数",
                              "default": 4, "min": 1, "max": 12}],
}
# Output-file suffix the panel must append/prompt for: runners refuse
# wrong suffixes with 400, so the contract must carry it (wiring113
# ran all 98 endpoints from contract fields alone and caught this).
# Default for file-out jobs is .csv; folder-out jobs carry None.
_OUT_SUFFIX = {
    "images-contact-sheet": ".png",
    "images-to-pdf": ".pdf",
    "pdf-merge": ".pdf",
    "sheets-merge": ".xlsx",
    "archive-zip": ".zip",
    "files-duplicates": ".json",
    "contacts-merge": ".vcf",
    "calendar-merge": ".ics",
    "text-merge": ".md",
}
_SRC_SUFFIX = {"archive-unzip": ".zip"}
_GROUP_PREFIXES = (
    ("docs-", "文档"), ("images-", "图片"), ("pdf-", "PDF"),
    ("sheets-", "表格"), ("archive-", "压缩包"), ("contacts-", "通讯录"),
    ("calendar-", "日历"), ("mail-", "邮件"), ("mbox-", "邮件"),
)


def _entry_group(job_id: str) -> str:
    for prefix, group in _GROUP_PREFIXES:
        if job_id.startswith(prefix):
            return group
    return "文件清单"


def catalog() -> Dict[str, Any]:
    jobs = [
        {
            "id": job_id,
            "cli": f"python -m src.cli {cli}",
            "title": title,
            "src_kind": src_kind,
            "out_kind": out_kind,
            "api_connected": job_id in _RUNNERS,
            "frontend_connected": job_id in _RUNNERS,
            "frontend_entry": {
                "method": "POST",
                "endpoint": f"/v1/real-jobs/run/{job_id}",
                "fields": ["src", "out", "options"],
                "src_kind": src_kind,
                "out_kind": out_kind,
                "group": _entry_group(job_id),
                "src_label": "源文件夹" if src_kind == "folder" else "源文件",
                "out_label": "输出文件夹" if out_kind == "folder" else "输出文件",
                "src_placeholder": "粘贴源路径",
                "src_suffix": _SRC_SUFFIX.get(job_id),
                "out_suffix": (
                    _OUT_SUFFIX.get(job_id, ".csv")
                    if out_kind == "file" else None
                ),
                "out_placeholder": (
                    f"粘贴输出路径（{_OUT_SUFFIX.get(job_id, '.csv')} "
                    "文件，不能在源里面）"
                    if out_kind == "file"
                    else "粘贴输出路径（不能在源里面）"
                ),
                "options": _ENTRY_OPTIONS.get(job_id, []),
            },
        }
        for job_id, cli, title, src_kind, out_kind in _CATALOG
    ]
    connected = sum(1 for j in jobs if j["api_connected"])
    return {
        "total": len(jobs),
        "api_connected": connected,
        "api_pending": len(jobs) - connected,
        "frontend_connected": connected,
        "jobs": jobs,
    }


class RealJobRunRequest(BaseModel):
    src: str = Field(min_length=1)
    out: str = Field(min_length=1)
    options: Optional[Dict[str, Any]] = None


@router.get("/catalog")
def get_catalog() -> Dict[str, Any]:
    return catalog()


@router.post("/run/{job_id}")
def run_job(job_id: str, req: RealJobRunRequest) -> Dict[str, Any]:
    known = {row[0] for row in _CATALOG}
    if job_id not in known:
        raise HTTPException(status_code=404, detail=f"unknown job: {job_id}")
    runner = _RUNNERS.get(job_id)
    if runner is None:
        raise HTTPException(
            status_code=501,
            detail=f"job {job_id} not API-connected yet (closure batch pending)",
        )
    try:
        manifest = runner(req.src, req.out, req.options or {})
    except ImportError as exc:
        # Declared library absent in this environment (pypdf/feedparser/
        # pysubs2 trio): honest 503 the panel can show with the library
        # name, never a bare 500. Same shape as text_tools_api.
        raise HTTPException(
            status_code=503,
            detail="library not installed in this environment: "
                   + str(exc.name or exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    summary = {
        k: v for k, v in manifest.items() if isinstance(v, (str, int, float, bool)) or v is None
    }
    return {"ok": True, "job_id": job_id, "manifest": summary}
