"""OCR 引擎输出形状判定唯一权威（ocr-check 2026-12-26）。

RapidOCR 原始结果是外部引擎数据面：行文本/置信度/box 形状
垃圾此前照收——置信度 NaN/Inf/负数/>1/bool/字符串进 JSON 与
感知面，box NaN/Inf/bool/字符串坐标进遮蔽区域面（下游
mask_image_regions fail-closed 崩），非文本行崩 AttributeError
整单 OCR 失败，bytes 文本读成空行。判定在此收口：

* 文本只认 str（bytes/bytearray 按 UTF-8 解码，替换坏字节），
  其余读 None（坏行跳过，好行保留）；
* 置信度只认真数值（bool/字符串不算），有限且钳到 [0, 1]，
  垃圾读 0.0（未知不冒充高置信）；
* box 点只认真数值坐标（bool/字符串不算），有限且
  |坐标| <= 1e8（40MP 图最大边长量级），坏 box 读 None
  （旧口径：坏 box 给 None，不整单失败）；
* 行数/单行字数封顶，引擎形状异常不无界进内存与 JSON。

OCR 门序/计数累加/矩形索引判定仍归 TS 核心
``sidecar/src/ocr-judgement.ts``，本模块只判数据形状。
"""
from __future__ import annotations

import math
from typing import List, Optional, Tuple

#: 单次识别行数上限（40MP 图面正常远低于此；超限判引擎形状异常）。
MAX_OCR_LINES = 10_000
#: 单行字数上限（超出截断后再遮蔽，不无界进 JSON/知识库）。
MAX_OCR_LINE_CHARS = 20_000
#: box 坐标绝对值上限。
MAX_BOX_COORD = 100_000_000.0
#: box 点数上限（RapidOCR 四点框；多边形面留余量）。
MAX_BOX_POINTS = 64


def ocr_text_or_none(value) -> Optional[str]:
    """行文本判定：str 原样、bytes 解码、其余 None。"""
    if isinstance(value, str):
        return value[:MAX_OCR_LINE_CHARS]
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode(
            "utf-8", "replace")[:MAX_OCR_LINE_CHARS]
    return None


def ocr_confidence_or_zero(value) -> float:
    """置信度判定：真数值有限钳 [0,1]，垃圾读 0.0。"""
    if type(value) not in (int, float):
        return 0.0
    number = float(value)
    if not math.isfinite(number):
        return 0.0
    return min(1.0, max(0.0, number))


def ocr_box_points_or_none(box) -> Optional[Tuple[List[float], List[float]]]:
    """box 点判定：返回 (xs, ys)，坏形状读 None。"""
    if box is None or isinstance(box, (str, bytes, dict)):
        return None
    try:
        points = list(box)
    except TypeError:
        return None
    if not points or len(points) > MAX_BOX_POINTS:
        return None
    xs: List[float] = []
    ys: List[float] = []
    for point in points:
        if isinstance(point, (str, bytes, dict)):
            return None
        try:
            coords = list(point)
        except TypeError:
            return None
        if len(coords) < 2:
            return None
        x, y = coords[0], coords[1]
        if type(x) not in (int, float) or type(y) not in (int, float):
            return None
        x, y = float(x), float(y)
        if not (math.isfinite(x) and math.isfinite(y)):
            return None
        if abs(x) > MAX_BOX_COORD or abs(y) > MAX_BOX_COORD:
            return None
        xs.append(x)
        ys.append(y)
    return xs, ys


def ocr_box_or_none(box) -> Optional[tuple]:
    """外接矩形判定（OcrLine 直构面）：四有限真数值或 None。"""
    if box is None or isinstance(box, (str, bytes, dict)):
        return None
    try:
        values = list(box)
    except TypeError:
        return None
    if len(values) != 4 or any(
            type(v) not in (int, float) or not math.isfinite(v)
            or abs(float(v)) > MAX_BOX_COORD for v in values):
        return None
    return tuple(float(v) for v in values)


# PaddleOCR audit (queue 115, 20261229, Apache-2.0, design
# learned, no code taken): detection then recognition,
# PP-Structure layout/table/formula stages turn pages into
# structured data, language packs are explicit, confidence
# filtering drops weak lines, and models auto-download on
# first use. Jarvis OCR runs only with a pinned local model,
# no unapproved weight download (download is outbound),
# a named language, a declared confidence floor, bounded
# pages, and no structured-output claim without the
# structure stage. Garbage reads None.


MAX_OCR_PAGES = 500


def judged_ocr_pipeline(*, model_pinned_local, auto_download,
                        owner_approved_download, language,
                        confidence_floor, pages,
                        claims_structure, structure_stage):
    flags = (model_pinned_local, auto_download,
             owner_approved_download, claims_structure,
             structure_stage)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(language) is not str:
        return None
    if type(confidence_floor) not in (int, float):
        return None
    if type(pages) is not int:
        return None
    if auto_download and not owner_approved_download:
        return "refuse_unapproved_model_download"
    if not model_pinned_local:
        return "refuse_unpinned_model"
    if not language or language == "*":
        return "refuse_unnamed_language"
    if not 0 < float(confidence_floor) <= 1:
        return "refuse_confidence_floor"
    if not 0 < pages <= MAX_OCR_PAGES:
        return "refuse_page_count"
    if claims_structure and not structure_stage:
        return "refuse_structure_claim_without_stage"
    return "run"


def ocr_pipeline_may_run(**kwargs) -> bool:
    return judged_ocr_pipeline(**kwargs) == "run"
# Tesseract audit (queue 116): OCR engine admission judgement.
# Design learned from tesseract-ocr/tesseract (Apache-2.0): engine and
# per-language .traineddata are separate installs, OEM selects the
# recogniser, PSM selects page segmentation, dpi drives accuracy.
# Jarvis is stricter: one OCR engine authority, traineddata only from
# the local registry (a remote fetch is an outbound download needing
# owner approval), language codes named explicitly, modes bounded,
# and a confidence floor so low-confidence text is never trusted raw.


_OCR_LANGUAGE_RE = None


def judged_ocr_engine_run(engine, language, traineddata_source, oem, psm,
                          dpi, min_confidence):
    """Return a named verdict, or None for garbage that must never run."""
    global _OCR_LANGUAGE_RE
    if not all(isinstance(v, str) for v in (engine, language,
                                            traineddata_source)):
        return None
    if any(type(v) is not int for v in (oem, psm, dpi, min_confidence)):
        return None
    if engine != "tesseract":
        return "refuse_second_engine"
    if _OCR_LANGUAGE_RE is None:
        import re
        _OCR_LANGUAGE_RE = re.compile(
            r"^[a-z]{3}(_[a-z]+)?(\+[a-z]{3}(_[a-z]+)?)*$")
    if not _OCR_LANGUAGE_RE.match(language):
        return "refuse_unregistered_language"
    if traineddata_source != "registry":
        return "refuse_remote_traineddata"
    if oem not in (0, 1, 2, 3):
        return "refuse_unknown_oem"
    if not 0 <= psm <= 13:
        return "refuse_unknown_psm"
    if not 72 <= dpi <= 600:
        return "refuse_dpi_out_of_range"
    if not 1 <= min_confidence <= 100:
        return "refuse_no_confidence_floor"
    return "run_local"


def ocr_engine_may_run(**kwargs) -> bool:
    return judged_ocr_engine_run(**kwargs) == "run_local"

# Umi-OCR audit (queue 117, 20261229, MIT, design learned,
# no code taken): offline batch/screenshot/document OCR --
# local engine (Paddle/Rapid plugins), ignore areas skip
# watermarks/headers (whole block inside the rectangle),
# layout post-processing restores reading order, searchable
# double-layer PDF, per-line confidence, local HTTP/CLI.
# Jarvis offline OCR batches run only under the same
# discipline, stricter: local engine only, no network
# upload ever, Space-bound, bounded batch, confidence
# always reported, HTTP loopback only. Garbage None.


OCR_LAYOUTS = ("multi_column", "single_column",
               "single_line", "code_indent", "none")
OCR_OUTPUTS = ("txt", "jsonl", "md", "csv", "double_layer_pdf")
MAX_OCR_BATCH_FILES = 10_000
MAX_OCR_IGNORE_AREAS = 64


def judged_offline_ocr_batch(*, engine_local, network_upload,
                             space_id, file_count,
                             ignore_areas, layout, output,
                             source_is_pdf,
                             confidence_reported, http_bind):
    if type(engine_local) is not bool \
            or type(network_upload) is not bool \
            or type(source_is_pdf) is not bool \
            or type(confidence_reported) is not bool:
        return None
    if type(space_id) is not str or type(layout) is not str \
            or type(output) is not str \
            or type(http_bind) is not str:
        return None
    if type(file_count) is not int:
        return None
    if not isinstance(ignore_areas, (list, tuple)) \
            or len(ignore_areas) > MAX_OCR_IGNORE_AREAS:
        return None
    for area in ignore_areas:
        if not isinstance(area, (list, tuple)) \
                or len(area) != 4 or any(
                    type(v) not in (int, float)
                    or not math.isfinite(v) for v in area):
            return None
    if not engine_local:
        return "refuse_not_local"
    if network_upload:
        return "refuse_network_upload"
    if not space_id:
        return "refuse_no_space"
    if not 1 <= file_count <= MAX_OCR_BATCH_FILES:
        return "refuse_unbounded_batch"
    if layout not in OCR_LAYOUTS:
        return "refuse_unknown_layout"
    if output not in OCR_OUTPUTS:
        return "refuse_unknown_output"
    if output == "double_layer_pdf" and not source_is_pdf:
        return "refuse_double_layer_needs_pdf"
    if not confidence_reported:
        return "refuse_no_confidence"
    if http_bind not in ("loopback", "none"):
        return "refuse_http_beyond_loopback"
    for x0, y0, x1, y1 in ignore_areas:
        if not (0.0 <= x0 < x1 <= 1.0
                and 0.0 <= y0 < y1 <= 1.0):
            return "refuse_bad_ignore_area"
    return "run"


def offline_ocr_batch_may_run(**kwargs) -> bool:
    return judged_offline_ocr_batch(**kwargs) == "run"

# EasyOCR audit (queue 118, 20261229, Apache-2.0, design
# learned, no code taken): Reader takes a language list --
# English is compatible with every language and languages
# sharing characters are usually compatible, but not all
# combinations are allowed; detection and recognition
# weights auto-download to ~/.EasyOCR/model on first use
# (download_enabled and model_storage_directory are
# configurable); GPU or CPU is a constructor choice.
# Jarvis is stricter: named compatible languages only
# (one non-English script group per reader), no unapproved
# weight download, an owner-approved model directory, a
# named device that really exists (no silent GPU claim or
# silent CPU fallback dressed as GPU), and no paragraph
# merge when per-line confidence is required. Garbage
# reads None and never runs.


_OCR_SCRIPT_GROUPS = {
    "en": "english",
    "fr": "latin", "de": "latin", "es": "latin",
    "it": "latin", "pt": "latin", "nl": "latin",
    "vi": "latin", "id": "latin", "ms": "latin",
    "tr": "latin", "pl": "latin", "cs": "latin",
    "ch_sim": "chinese_simplified",
    "ch_tra": "chinese_traditional",
    "ja": "japanese", "ko": "korean", "th": "thai",
    "ar": "arabic", "fa": "arabic", "ur": "arabic",
    "hi": "devanagari", "mr": "devanagari",
    "ne": "devanagari",
    "ru": "cyrillic", "uk": "cyrillic", "bg": "cyrillic",
    "be": "cyrillic", "mn": "cyrillic",
}
MAX_OCR_READER_LANGUAGES = 4


def judged_multilingual_reader(*, languages, download_enabled,
                               owner_approved_download,
                               model_dir_owner_approved, device,
                               gpu_present, paragraph_merge,
                               confidence_required):
    flags = (download_enabled, owner_approved_download,
             model_dir_owner_approved, gpu_present,
             paragraph_merge, confidence_required)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(device) is not str:
        return None
    if type(languages) not in (list, tuple):
        return None
    if any(type(code) is not str for code in languages):
        return None
    if not 1 <= len(languages) <= MAX_OCR_READER_LANGUAGES:
        return "refuse_language_count"
    if len(set(languages)) != len(languages):
        return "refuse_duplicate_language"
    if any(code not in _OCR_SCRIPT_GROUPS for code in languages):
        return "refuse_unknown_language_code"
    groups = {_OCR_SCRIPT_GROUPS[code] for code in languages}
    groups.discard("english")
    if len(groups) > 1:
        return "refuse_incompatible_language_scripts"
    if download_enabled and not owner_approved_download:
        return "refuse_unapproved_model_download"
    if not model_dir_owner_approved:
        return "refuse_unapproved_model_directory"
    if device not in ("cpu", "gpu"):
        return "refuse_unknown_device"
    if device == "gpu" and not gpu_present:
        return "refuse_gpu_claim_without_gpu"
    if paragraph_merge and confidence_required:
        return "refuse_paragraph_merge_drops_confidence"
    return "run"


def multilingual_reader_may_run(**kwargs) -> bool:
    return judged_multilingual_reader(**kwargs) == "run"

# Surya audit (queue 119, 20261229, code Apache-2.0,
# weights modified OpenRAIL-M restricted -- design
# learned, no code or weights taken): one VLM emits
# layout blocks with labels, a reading order, OCR text
# and table HTML. Jarvis layout analysis runs only
# under stricter discipline: block labels from a named
# registry, reading order a total order over the
# blocks, table HTML whitelisted to table/tr/th/td
# with colspan/rowspan only, the weights licence
# named and inside its threshold (Apache covers the
# code, never the weights), no competing use, model
# pinned local with no unapproved download, bounded
# pages. Garbage reads None and never runs.


LAYOUT_BLOCK_LABELS = (
    "Table", "Picture", "SectionHeader", "Equation",
    "Form", "Text", "Caption", "Footnote", "ListItem",
    "PageHeader", "PageFooter", "Code", "Figure")
LAYOUT_WEIGHTS_LICENSES = (
    "openrail_m_under_threshold", "commercial_licensed",
    "permissive_weights_verified")
MAX_LAYOUT_BLOCKS = 10_000
MAX_TABLE_HTML_CHARS = 1_000_000
_TABLE_TAG_RE = None
_TABLE_ATTR_RE = None


def judged_layout_analysis(*, block_labels, reading_order,
                           table_html, weights_license,
                           competes_with_datalab,
                           model_pinned_local,
                           auto_download,
                           owner_approved_download, pages):
    global _TABLE_TAG_RE, _TABLE_ATTR_RE
    flags = (competes_with_datalab, model_pinned_local,
             auto_download, owner_approved_download)
    if any(type(flag) is not bool for flag in flags):
        return None
    if type(weights_license) is not str \
            or type(table_html) is not str:
        return None
    if type(pages) is not int:
        return None
    if not isinstance(block_labels, (list, tuple)) \
            or not 1 <= len(block_labels) <= MAX_LAYOUT_BLOCKS \
            or any(type(v) is not str for v in block_labels):
        return None
    if not isinstance(reading_order, (list, tuple)) \
            or any(type(v) is not int for v in reading_order):
        return None
    if len(table_html) > MAX_TABLE_HTML_CHARS:
        return None
    if weights_license not in LAYOUT_WEIGHTS_LICENSES \
            or competes_with_datalab:
        return "refuse_weights_license"
    if auto_download and not owner_approved_download:
        return "refuse_unapproved_model_download"
    if not model_pinned_local:
        return "refuse_unpinned_model"
    if not 0 < pages <= MAX_OCR_PAGES:
        return "refuse_page_count"
    if any(label not in LAYOUT_BLOCK_LABELS
           for label in block_labels):
        return "refuse_unregistered_block_label"
    if sorted(reading_order) != list(range(len(block_labels))):
        return "refuse_reading_order_not_total"
    if table_html:
        if _TABLE_TAG_RE is None:
            import re
            _TABLE_TAG_RE = re.compile(
                r"</?([a-zA-Z][a-zA-Z0-9]*)")
            _TABLE_ATTR_RE = re.compile(
                r"<[a-zA-Z][a-zA-Z0-9]*\s+([a-zA-Z-]+)\s*=")
        if any(tag.lower() not in ("table", "tr", "th", "td")
               for tag in _TABLE_TAG_RE.findall(table_html)):
            return "refuse_table_html_not_whitelisted"
        if any(attr.lower() not in ("colspan", "rowspan")
               for attr in _TABLE_ATTR_RE.findall(table_html)):
            return "refuse_table_html_not_whitelisted"
    return "run"


def layout_analysis_may_run(**kwargs) -> bool:
    return judged_layout_analysis(**kwargs) == "run"
