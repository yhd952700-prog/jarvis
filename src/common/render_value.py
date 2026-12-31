"""Render judgement sole authority (render-check 2026-12-27).

Residual render surfaces took tampered shapes straight into
rendered output: workflow template rendering crashed on a
container template and echoed container values via ``str()``
repr (secret fields included) unbounded; skill-prompt rendering
crashed on garbage budget/rows, let a huge budget blow past the
skill text cap, read ``enabled="false"`` as enabled, and rode a
container skill name (secret included) into the injection block;
desktop startup/status rendering crashed on a garbage payload,
rode container stage/elapsed into the label, and read
``running="false"`` with a healthy payload as running. Garbage
now fails closed: only bounded real text/scalars render, only
real True enables/runs, budgets are judged and capped, nothing
echoes. Text judgement delegates to ``show_value.display_text``.

render-check-b: the pdf-render dual-engine adapter stringified
a container space into the IPC envelope, crashed on unhashable
method / bare-string params / non-mapping response, echoed
unknown method, container errors and transport exceptions,
let secret params ride, and refilled a tampered verdict raw
(container engine, ``enabled="false"`` status, unknown action
falling through). Envelope/params/error judgement delegates
to ``failure_value``; only the TS core's real verdict shape
per method refills.
"""
from __future__ import annotations

import math
from typing import Any, Mapping

from .show_value import display_text, mapping_or_empty

__all__ = [
    "MAX_RENDER_CHARS",
    "judged_budget",
    "judged_pdf_method",
    "judged_pdf_params",
    "judged_pdf_space",
    "pdf_error_parts",
    "pdf_verdict_or_none",
    "mapping_or_empty",
    "render_flag",
    "render_name",
    "render_rows",
    "render_scalar",
    "render_template",
    "judged_a2ui_surface",
    "a2ui_surface_may_apply",
    "judged_3d_backend",
    "scene_may_start",
    "judged_scene_asset",
    "scene_asset_may_load",
]

MAX_RENDER_CHARS = 20000
MAX_BUDGET = 8000


def render_template(value: Any) -> str:
    """Real bounded template text only; garbage renders empty."""
    if not isinstance(value, str) or len(value) > MAX_RENDER_CHARS:
        return ""
    return value


def render_scalar(value: Any) -> str:
    """Bounded scalar for template substitution; containers empty.

    Dict/list reprs (secret fields included), bool, NaN/inf and
    unbounded text never ride into rendered instructions.
    """
    if type(value) is str:
        return value[:MAX_RENDER_CHARS]
    if type(value) is int:
        return str(value) if abs(value) <= 10**18 else ""
    if type(value) is float:
        return repr(value) if math.isfinite(value) else ""
    return ""


def judged_budget(value: Any, default: int = MAX_BUDGET) -> int:
    """Real int budget clamped [0, MAX_BUDGET]; garbage default."""
    if type(value) is not int:
        return default
    return max(0, min(value, MAX_BUDGET))


def render_rows(value: Any) -> list:
    """Real sequence of mapping rows only; bare text is no rows."""
    if isinstance(value, (str, bytes)) or type(value) not in (list, tuple):
        return []
    return [row for row in value if isinstance(row, Mapping)]


def render_flag(value: Any) -> bool:
    """Only real True enables/runs; ``"false"`` never does."""
    return value is True


def render_name(value: Any, fallback: str = "未命名技能") -> str:
    """Bounded real display name; container repr never rides."""
    text = display_text(value, 80).replace("<", "").replace(">", "").strip()
    return text or fallback


# --- pdf render dual-engine adapter + verdict refill (render-check-b) ---

def judged_pdf_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_pdf_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_pdf_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def pdf_error_parts(error) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "pdf-render core refused"
    return parts


_PDF_RAISE_SOURCES = {
    "scale_gate": {"scale"},
    "open_gate": {"isinstance", "truthy", "len"},
    "header_gate": {"header"},
    "load_outcome": {"import"},
    "document_outcome": {"message", "len"},
    "info_plan": set(),
    "page_gate": {"page_index"},
    "render_size": {"width", "height"},
    "status_shape": {"version_bool"},
}

_PDF_ACTIONS = {
    "scale_gate": {"raise", "raise_scale", "proceed"},
    "open_gate": {"raise", "raise_empty", "raise_too_big",
                  "proceed_header"},
    "header_gate": {"raise", "raise_header", "proceed_load"},
    "load_outcome": {"raise", "raise_unavailable", "proceed_open"},
    "document_outcome": {"raise", "raise_unavailable_passthrough",
                         "raise_encrypted", "raise_corrupt",
                         "raise_no_pages", "raise_too_many_pages",
                         "accept"},
    "info_plan": {"info"},
    "page_gate": {"raise", "raise_page_range", "proceed"},
    "render_size": {"raise", "raise_too_many_pixels", "proceed"},
    "status_shape": {"raise", "status"},
}


def _pdf_int(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def pdf_verdict_or_none(method, params, verdict):
    """Only the TS pdf-render core's real verdict shape per method.

    Tampered verdicts (non-mapping, container/unknown action,
    garbage status fields, page counts disagreeing with the
    probed facts) read None; the caller fails closed neutral.
    """
    if type(verdict) is not dict or type(method) is not str \
            or method not in _PDF_ACTIONS:
        return None
    action = verdict.get("action")
    if type(action) is not str or action not in _PDF_ACTIONS[method]:
        return None
    facts = params if type(params) is dict else {}
    keys = set(verdict)
    if action == "raise":
        if keys != {"action", "source"} \
                or type(verdict["source"]) is not str \
                or verdict["source"] not in _PDF_RAISE_SOURCES[method]:
            return None
        return dict(verdict)
    if action in ("proceed", "proceed_header", "proceed_load",
                  "proceed_open", "raise_empty", "raise_header",
                  "raise_unavailable", "raise_unavailable_passthrough",
                  "raise_encrypted", "raise_corrupt", "raise_no_pages"):
        # page_gate proceed carries page_count, handled below.
        if method == "page_gate" and action == "proceed":
            pass
        elif keys != {"action"}:
            return None
        else:
            return dict(verdict)
    if action == "raise_scale":
        if keys != {"action", "min_scale", "max_scale"} \
                or verdict["min_scale"] != 0.5 \
                or verdict["max_scale"] != 3.0 \
                or type(verdict["min_scale"]) not in (int, float) \
                or type(verdict["max_scale"]) not in (int, float):
            return None
        return dict(verdict)
    if action == "raise_too_big":
        length = facts.get("length")
        if keys != {"action", "size_mb", "max_mb"} \
                or verdict["max_mb"] != 20 \
                or not _pdf_int(verdict["size_mb"], 20, 10 ** 9) \
                or type(length) is not int \
                or verdict["size_mb"] != length // (1024 * 1024):
            return None
        return dict(verdict)
    if action in ("accept", "raise_too_many_pages"):
        page_count = verdict.get("page_count")
        if page_count != facts.get("page_count") \
                or type(page_count) is not int:
            return None
        if action == "accept":
            if keys != {"action", "page_count"} \
                    or not 1 <= page_count <= 300:
                return None
        elif keys != {"action", "page_count", "max_pages"} \
                or verdict["max_pages"] != 300 or page_count <= 300:
            return None
        return dict(verdict)
    if action == "info":
        page_count = verdict.get("page_count")
        if keys != {"action", "page_count", "indices"} \
                or page_count != facts.get("page_count") \
                or not _pdf_int(page_count, 0, 300) \
                or verdict["indices"] != list(range(page_count)):
            return None
        return dict(verdict)
    if action in ("proceed", "raise_page_range") \
            and method == "page_gate":
        page_count = verdict.get("page_count")
        if keys != {"action", "page_count"} \
                or page_count != facts.get("page_count") \
                or not _pdf_int(page_count, 0, 300):
            return None
        return dict(verdict)
    if action == "raise_too_many_pixels":
        if keys != {"action", "max_mp"} or verdict["max_mp"] != 40:
            return None
        return dict(verdict)
    if action == "status":
        if keys != {"action", "engine", "enabled", "version_source",
                    "max_pdf_mb", "max_pages"} \
                or verdict["engine"] != "pypdfium2" \
                or type(verdict["enabled"]) is not bool \
                or type(verdict["version_source"]) is not str \
                or verdict["version_source"] not in ("version", "none") \
                or (not verdict["enabled"]
                    and verdict["version_source"] != "none") \
                or verdict["max_pdf_mb"] != 20 \
                or verdict["max_pages"] != 300:
            return None
        return dict(verdict)
    return None


# A2UI audit (20261229, Apache-2.0, design learned, no code
# taken): an agent describes UI as declarative JSON and the host
# renders only components from its own trusted catalog -- the
# agent never sends executable HTML/JS. Jarvis keeps that
# boundary as judgement: catalog-external components and any
# code-carrying payload refuse by name, surface lifecycle is
# explicit (create once, update/delete only while open), the
# component count is bounded, garbage reads None.
A2UI_MESSAGES = ("createSurface", "updateComponents",
                 "updateDataModel", "deleteSurface")
MAX_A2UI_COMPONENTS = 128


def _a2ui_names(value):
    if type(value) not in (list, tuple) or not value:
        return None
    if any(type(name) is not str or not name
           or len(name) > 128 for name in value):
        return None
    return tuple(value)


def judged_a2ui_surface(message, *, surface_open, catalog,
                        component_types, carries_code):
    if type(message) is not str:
        return None
    if type(surface_open) is not bool \
            or type(carries_code) is not bool:
        return None
    names = _a2ui_names(catalog)
    if names is None:
        return None
    if type(component_types) not in (list, tuple) or any(
            type(name) is not str or not name
            for name in component_types):
        return None
    if message not in A2UI_MESSAGES:
        return "refuse_unknown_message"
    if carries_code:
        return "refuse_executable_code"
    if message == "createSurface" and surface_open:
        return "refuse_surface_already_open"
    if message != "createSurface" and not surface_open:
        return "refuse_no_open_surface"
    if len(component_types) > MAX_A2UI_COMPONENTS:
        return "refuse_too_many_components"
    if message == "updateComponents" and not component_types:
        return "refuse_empty_components"
    if any(name not in names for name in component_types):
        return "refuse_component_outside_catalog"
    return "apply"


def a2ui_surface_may_apply(message, **kwargs) -> bool:
    return judged_a2ui_surface(message, **kwargs) == "apply"


# Three.js audit (queue 110, 20261229, MIT, design learned, no
# code taken; r188 = npm 0.188.0, 2026-12-21): three stays on
# 0.x where every minor revision may break APIs, so a caret
# range silently floats onto an untested engine -- the exact
# revision is pinned and upgraded only with regression. One
# 3D engine only (no second engine beside three), renderer
# named (WebGL2 default since r118, WebGPU explicit), GPU
# resources are manual so dispose-on-unmount is mandatory,
# pixel ratio bounded for low-spec machines, and degradation
# may cut only fps/particles/shadows, never the mascots or
# scene content. Garbage reads None and never renders.
THREE_PINNED_REVISION = "0.188.0"
THREE_RENDERERS = ("webgl2", "webgpu")
THREE_DEGRADE_ALLOWED = ("fps", "particles", "shadows")
MAX_THREE_PIXEL_RATIO = 2.0


def judged_three_scene(*, revision, renderer, engines,
                       pixel_ratio, dispose_on_unmount, degrade):
    if type(revision) is not str or type(renderer) is not str:
        return None
    if type(engines) not in (list, tuple) or any(
            type(name) is not str for name in engines):
        return None
    if type(pixel_ratio) not in (int, float) \
            or type(pixel_ratio) is bool:
        return None
    if type(dispose_on_unmount) is not bool:
        return None
    if type(degrade) not in (list, tuple) or any(
            type(name) is not str for name in degrade):
        return None
    if revision != THREE_PINNED_REVISION:
        return "refuse_unpinned_revision"
    if tuple(engines) != ("three",):
        return "refuse_second_engine"
    if renderer not in THREE_RENDERERS:
        return "refuse_unknown_renderer"
    if not dispose_on_unmount:
        return "refuse_no_disposal"
    if not 0 < pixel_ratio <= MAX_THREE_PIXEL_RATIO:
        return "refuse_pixel_ratio"
    if any(name not in THREE_DEGRADE_ALLOWED for name in degrade):
        return "refuse_degrade_scope"
    return "render"


def three_scene_may_render(**kwargs) -> bool:
    return judged_three_scene(**kwargs) == "render"


def judged_3d_backend(*, engine, requested, webgpu_supported,
                      init_awaited, scene_created, dispose_plan):
    """Babylon audit 2026-12-29: backend chosen at startup, never swapped.

    Three.js stays the sole 3D engine (no second engine authority).
    WebGPU only when really supported and async init awaited; otherwise
    the WebGL2 fallback is named, never silently claimed as WebGPU.
    A scene already created cannot swap backend. GPU disposal plan is
    required before start. Garbage reads None, never starts.
    """
    if type(engine) is not str or type(requested) is not str \
            or engine != "three" or requested not in ("webgpu", "webgl2"):
        return None
    flags = (webgpu_supported, init_awaited, scene_created, dispose_plan)
    if any(not isinstance(f, bool) for f in flags):
        return None
    if scene_created or not dispose_plan:
        return None
    if requested == "webgl2":
        return "webgl2"
    if webgpu_supported and init_awaited:
        return "webgpu"
    return "webgl2_fallback"


def scene_may_start(**kwargs) -> bool:
    return judged_3d_backend(**kwargs) is not None


# Godot audit (queue 112, 20261229, MIT, design learned, no
# code taken): everything is a reusable scene subtree wired
# by typed signals, autoload singletons are global-state
# debt to spend sparingly, resources are shared by
# reference unless duplicated (mutating a shared resource
# corrupts every instance), and nodes are freed deferred
# (queue_free) so in-flight signals never touch dead
# nodes. Jarvis scene instances mount only from the
# registered catalog under the same discipline; three.js
# stays the sole 3D engine. Garbage reads None.
MAX_SCENE_SINGLETONS = 3
MAX_SCENE_NODES = 5000
SCENE_SIGNAL_ARG_TYPES = ("str", "int", "float", "bool")


def judged_scene_instance(*, scene, catalog, signals,
                          singletons,
                          mutates_shared_resource,
                          node_count, deferred_free):
    if type(scene) is not str:
        return None
    if type(catalog) not in (list, tuple) or any(
            type(name) is not str for name in catalog):
        return None
    if type(signals) not in (list, tuple):
        return None
    for signal in signals:
        if type(signal) not in (list, tuple) \
                or len(signal) != 2 \
                or type(signal[0]) is not str \
                or type(signal[1]) not in (list, tuple) \
                or any(type(arg) is not str
                       for arg in signal[1]):
            return None
    if type(singletons) not in (list, tuple) or any(
            type(name) is not str for name in singletons):
        return None
    if type(mutates_shared_resource) is not bool:
        return None
    if type(node_count) is not int:
        return None
    if type(deferred_free) is not bool:
        return None
    if scene not in catalog:
        return "refuse_unregistered_scene"
    for name, arg_types in signals:
        if not name or not arg_types or any(
                arg not in SCENE_SIGNAL_ARG_TYPES
                for arg in arg_types):
            return "refuse_untyped_signal"
    if len(singletons) > MAX_SCENE_SINGLETONS \
            or len(set(singletons)) != len(singletons) \
            or any(not name for name in singletons):
        return "refuse_singleton_debt"
    if mutates_shared_resource:
        return "refuse_shared_resource_mutation"
    if not 0 < node_count <= MAX_SCENE_NODES:
        return "refuse_node_count"
    if not deferred_free:
        return "refuse_immediate_free"
    return "mount"


def scene_instance_may_mount(**kwargs) -> bool:
    return judged_scene_instance(**kwargs) == "mount"
# PlayCanvas audit (queue 113, 20261229, MIT engine, design
# learned, no code taken; hosted editor not taken): its asset
# registry streams assets async with preload flags so the first
# screen appears fast and the rest loads on demand, unloadable
# to keep memory low. Jarvis keeps Three.js as sole engine and
# that boundary as judgement: only registry assets load (remote
# URLs and executable script assets refuse by name), preload is
# size-bounded (large assets must lazy-load), an unload plan is
# mandatory, garbage reads None and never loads.


SCENE_ASSET_TYPES = ("container", "texture", "audio",
                     "animation", "material")
MAX_SCENE_ASSET_BYTES = 64 * 1024 * 1024
MAX_SCENE_PRELOAD_BYTES = 16 * 1024 * 1024


def judged_scene_asset(*, engine, asset_type, source, preload,
                       size_bytes, unload_plan):
    if type(engine) is not str or type(asset_type) is not str \
            or type(source) is not str:
        return None
    if type(preload) is not bool or type(unload_plan) is not bool:
        return None
    if type(size_bytes) is not int \
            or not 1 <= size_bytes <= MAX_SCENE_ASSET_BYTES:
        return None
    if engine != "three":
        return "refuse_second_engine"
    if asset_type == "script":
        return "refuse_executable_asset"
    if asset_type not in SCENE_ASSET_TYPES:
        return "refuse_unknown_asset_type"
    if source != "registry":
        return "refuse_unregistered_source"
    if not unload_plan:
        return "refuse_no_unload_plan"
    if preload and size_bytes > MAX_SCENE_PRELOAD_BYTES:
        return "refuse_preload_too_large"
    return "load_preload" if preload else "load_lazy"


def scene_asset_may_load(**kwargs) -> bool:
    return judged_scene_asset(**kwargs) in ("load_preload", "load_lazy")


# React Three Fiber audit (queue 114, 20261229, MIT, design
# learned, no code taken): declarative three.js rendering
# with frameloop always/demand/never -- demand draws only
# after invalidate(), never hands the loop to an advance()
# owner; per-frame state updates re-render the UI layer
# 60x/s (refs instead); a positive render priority takes
# over rendering, so a named owner must render manually;
# primitives are never auto-disposed; fiber/react majors
# pair (9<->19, 8<->18). Jarvis declarative 3D loops run
# only under the same discipline; three.js stays the sole
# 3D engine. Garbage reads None, never runs.


R3F_FRAMELOOPS = ("always", "demand", "never")
R3F_REACT_PAIRING = {9: 19, 8: 18}


def judged_declarative_loop(*, fiber_major, react_major,
                            frameloop, invalidate_source,
                            advance_owner,
                            per_frame_state_update,
                            render_priority,
                            manual_render_owner,
                            primitive_disposal_owner):
    if type(fiber_major) is not int \
            or type(react_major) is not int:
        return None
    if type(frameloop) is not str or frameloop not in R3F_FRAMELOOPS:
        return None
    if type(invalidate_source) is not str \
            or type(advance_owner) is not str \
            or type(manual_render_owner) is not str \
            or type(primitive_disposal_owner) is not str:
        return None
    if type(per_frame_state_update) is not bool:
        return None
    if type(render_priority) is not int:
        return None
    if R3F_REACT_PAIRING.get(fiber_major) != react_major:
        return "refuse_version_pairing"
    if frameloop == "demand" and not invalidate_source:
        return "refuse_demand_without_invalidate"
    if frameloop == "never" and not advance_owner:
        return "refuse_never_without_advance_owner"
    if per_frame_state_update:
        return "refuse_per_frame_state_update"
    if render_priority > 0 and not manual_render_owner:
        return "refuse_priority_without_render_owner"
    if not primitive_disposal_owner:
        return "refuse_primitive_without_disposal_owner"
    return "run"


def declarative_loop_may_run(**kwargs) -> bool:
    return judged_declarative_loop(**kwargs) == "run"


# Excalidraw audit (queue 127, 20261229, MIT, design learned,
# no code taken): infinite hand-drawn whiteboard, open JSON
# scene of typed elements, images embedded as base64 files,
# web embeds, PNG/SVG/JSON export, live collaboration and
# share links end-to-end encrypted with the key in the URL
# fragment -- anyone holding the full link can join. Jarvis
# had 3D scene/asset judgements but no whiteboard authority.
# Stricter than upstream: scene bound to a named Space,
# elements and embedded files bounded, web embeds refused,
# sharing needs owner approval, a key on the server refuses
# the E2EE claim, garbage reads None and never opens.


WHITEBOARD_EXPORTS = ("png", "svg", "json")
WHITEBOARD_MAX_ELEMENTS = 10000
WHITEBOARD_MAX_EMBEDDED_BYTES = 33554432


def judged_whiteboard_scene(*, space_id, format_version,
                            element_count, embedded_file_bytes,
                            web_embed_count, collaboration,
                            share_approved,
                            encryption_key_on_server,
                            export_format):
    if type(space_id) is not str:
        return None
    if type(format_version) is not int \
            or type(element_count) is not int \
            or type(embedded_file_bytes) is not int \
            or type(web_embed_count) is not int:
        return None
    if embedded_file_bytes < 0 or web_embed_count < 0:
        return None
    for flag in (collaboration, share_approved,
                 encryption_key_on_server):
        if type(flag) is not bool:
            return None
    if export_format not in WHITEBOARD_EXPORTS:
        return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if format_version < 1:
        return "refuse_unversioned_scene"
    if not 1 <= element_count <= WHITEBOARD_MAX_ELEMENTS:
        return "refuse_element_count_out_of_bounds"
    if embedded_file_bytes > WHITEBOARD_MAX_EMBEDDED_BYTES:
        return "refuse_embedded_files_too_large"
    if web_embed_count > 0:
        return "refuse_web_embed_not_admitted"
    if collaboration and not share_approved:
        return "refuse_share_unapproved"
    if collaboration and encryption_key_on_server:
        return "refuse_encryption_key_on_server"
    return "open"


def whiteboard_scene_may_open(**kwargs) -> bool:
    return judged_whiteboard_scene(**kwargs) == "open"


# Mermaid audit (queue 128, 20261229, MIT, design learned,
# no code taken): diagrams defined as text next to the code
# or docs they describe, diffable, rendered to SVG; 20+
# diagram types. Diagram text is untrusted input: upstream
# securityLevel strict (default) encodes HTML tags in text
# and disables click callbacks, antiscript/loose allow HTML
# and clicks, sandbox renders in a sandboxed iframe. Jarvis
# had 3D/whiteboard judgements but no text-diagram authority.
# Stricter than upstream: named Space, registered diagram
# type only, strict/sandbox only (loose/antiscript refused),
# no click callbacks, no HTML labels, no external images,
# bounded source and node count, garbage reads None.
TEXT_DIAGRAM_TYPES = (
    "flowchart", "sequence", "class", "state", "er", "gantt",
    "pie", "mindmap", "timeline", "journey", "gitgraph",
    "quadrant", "xychart", "sankey", "architecture", "block",
    "kanban", "packet", "radar", "requirement", "c4",
)
TEXT_DIAGRAM_MAX_SOURCE_CHARS = 50000
TEXT_DIAGRAM_MAX_NODES = 500


def judged_text_diagram(*, space_id, diagram_type, source_chars,
                        node_count, security_level,
                        click_callbacks, html_labels,
                        external_image_count):
    if type(space_id) is not str \
            or type(diagram_type) is not str \
            or type(security_level) is not str:
        return None
    if type(source_chars) is not int \
            or type(node_count) is not int \
            or type(external_image_count) is not int:
        return None
    if external_image_count < 0:
        return None
    for flag in (click_callbacks, html_labels):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if diagram_type not in TEXT_DIAGRAM_TYPES:
        return "refuse_unregistered_diagram_type"
    if security_level not in ("strict", "sandbox"):
        return "refuse_security_level"
    if click_callbacks:
        return "refuse_click_callbacks"
    if html_labels:
        return "refuse_html_labels"
    if external_image_count > 0:
        return "refuse_external_images"
    if not 1 <= source_chars <= TEXT_DIAGRAM_MAX_SOURCE_CHARS:
        return "refuse_source_out_of_bounds"
    if not 1 <= node_count <= TEXT_DIAGRAM_MAX_NODES:
        return "refuse_node_count_out_of_bounds"
    return "render"


def text_diagram_may_render(**kwargs) -> bool:
    return judged_text_diagram(**kwargs) == "render"
# ECharts audit (queue 129, 20261229, Apache-2.0, design
# learned, no code taken; NOTICE Copyright The Apache
# Software Foundation, d3/zrender subcomponents BSD-3):
# interactive charts from a declarative option object --
# series, dataset, visualMap, tooltip formatters that may
# be JavaScript functions, canvas/SVG renderer, progressive
# rendering. Jarvis had scene/whiteboard judgements but no
# chart authority. Stricter than upstream: chart bound to a
# named Space, registered series types only, bounded data
# points, option is data not code, remote dataset needs
# owner approval, dispose planned, garbage reads None.


CHART_RENDERERS = ("canvas", "svg")
CHART_SERIES_TYPES = (
    "line", "bar", "pie", "scatter", "radar", "heatmap",
    "tree", "treemap", "sunburst", "sankey", "funnel",
    "gauge", "candlestick", "boxplot", "graph", "map",
)
CHART_MAX_DATA_POINTS = 100000


def judged_chart_option(*, space_id, renderer, series_types,
                        data_points, formatter_is_code,
                        dataset_remote, remote_approved,
                        dispose_planned):
    if type(space_id) is not str:
        return None
    if type(renderer) is not str or renderer not in CHART_RENDERERS:
        return None
    if type(series_types) is not tuple or any(
            type(item) is not str for item in series_types):
        return None
    if type(data_points) is not int or data_points < 0:
        return None
    for flag in (formatter_is_code, dataset_remote,
                 remote_approved, dispose_planned):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if not series_types:
        return "refuse_no_series"
    if any(item not in CHART_SERIES_TYPES
           for item in series_types):
        return "refuse_unregistered_series_type"
    if not 1 <= data_points <= CHART_MAX_DATA_POINTS:
        return "refuse_data_points_out_of_bounds"
    if formatter_is_code:
        return "refuse_formatter_is_code"
    if dataset_remote and not remote_approved:
        return "refuse_remote_dataset_unapproved"
    if not dispose_planned:
        return "refuse_no_dispose_plan"
    return "render"


def chart_option_may_render(**kwargs) -> bool:
    return judged_chart_option(**kwargs) == "render"


# Chart.js audit (queue 131, 20261229, MIT, design learned,
# no code taken): eight canvas chart types with defaults for
# animation/tooltips/legends/responsive resize; canvas avoids
# thousands of DOM nodes so large datasets stay performant,
# but canvas is invisible to screen readers (text alternative
# is the author's job) and a canvas cannot be reused until
# the previous chart instance is destroyed. Jarvis had
# text-diagram/whiteboard judgements but no canvas-chart
# authority. Stricter than upstream: named Space, registered
# type only, bounded datasets/points, decimation required
# past the point budget, text alternative required,
# reduced-motion disables animation, destroy plan required,
# registered plugins only, garbage reads None.
CANVAS_CHART_TYPES = (
    "line", "bar", "doughnut", "pie", "radar", "polarArea",
    "bubble", "scatter",
)
CANVAS_CHART_MAX_DATASETS = 16
CANVAS_CHART_MAX_POINTS = 100000
CANVAS_CHART_DECIMATION_THRESHOLD = 10000


def judged_canvas_chart(*, space_id, chart_type, dataset_count,
                        point_count, decimation,
                        text_alternative, animation,
                        reduced_motion, destroy_on_unmount,
                        plugin_count, plugins_registered):
    if type(space_id) is not str or type(chart_type) is not str:
        return None
    if type(dataset_count) is not int \
            or type(point_count) is not int \
            or type(plugin_count) is not int:
        return None
    if point_count < 0 or plugin_count < 0:
        return None
    for flag in (decimation, text_alternative, animation,
                 reduced_motion, destroy_on_unmount,
                 plugins_registered):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if chart_type not in CANVAS_CHART_TYPES:
        return "refuse_unregistered_chart_type"
    if not text_alternative:
        return "refuse_no_text_alternative"
    if not destroy_on_unmount:
        return "refuse_no_destroy_plan"
    if animation and reduced_motion:
        return "refuse_animation_ignores_reduced_motion"
    if plugin_count > 0 and not plugins_registered:
        return "refuse_unregistered_plugins"
    if not 1 <= dataset_count <= CANVAS_CHART_MAX_DATASETS:
        return "refuse_dataset_count_out_of_bounds"
    if not 1 <= point_count <= CANVAS_CHART_MAX_POINTS:
        return "refuse_point_count_out_of_bounds"
    if point_count > CANVAS_CHART_DECIMATION_THRESHOLD \
            and not decimation:
        return "refuse_decimation_required"
    return "draw"


def canvas_chart_may_draw(**kwargs) -> bool:
    return judged_canvas_chart(**kwargs) == "draw"
# D3 audit (queue 130, ISC design learned, no code copied):
# D3 binds data to DOM/SVG/Canvas marks through scales, axes,
# shapes and transitions across ~30 micro-modules. It is a
# low-level toolkit: accessibility, provenance and DOM cost
# are the host app's job. Jarvis had 3D/whiteboard judgements
# but no data-viz binding authority. Stricter than upstream:
# exact pinned local bundle (CDN refused), registered modules
# only, named Space, labelled source, SVG mark budget with
# Canvas above it, text alternative required, colour never
# the sole encoding, bounded transitions honouring reduced
# motion, garbage reads None and never renders.


DATA_VIZ_MODULES = (
    "d3-array", "d3-axis", "d3-brush", "d3-chord", "d3-color",
    "d3-contour", "d3-delaunay", "d3-dispatch", "d3-drag",
    "d3-dsv", "d3-ease", "d3-fetch", "d3-force", "d3-format",
    "d3-geo", "d3-hierarchy", "d3-interpolate", "d3-path",
    "d3-polygon", "d3-quadtree", "d3-random", "d3-scale",
    "d3-scale-chromatic", "d3-selection", "d3-shape",
    "d3-time", "d3-time-format", "d3-timer", "d3-transition",
    "d3-zoom",
)
DATA_VIZ_SVG_MAX_MARKS = 10000
DATA_VIZ_MAX_TRANSITION_MS = 2000


def judged_data_viz_binding(*, space_id, version,
                            bundle_source, modules,
                            mark_count, renderer,
                            source_labelled,
                            text_alternative,
                            colour_sole_encoding,
                            transition_ms,
                            reduced_motion_respected):
    if type(space_id) is not str or type(version) is not str:
        return None
    if type(bundle_source) is not str \
            or bundle_source not in ("local", "cdn"):
        return None
    if type(modules) not in (tuple, list) or any(
            type(m) is not str for m in modules):
        return None
    if type(mark_count) is not int or mark_count < 1:
        return None
    if type(renderer) is not str or renderer not in ("svg", "canvas"):
        return None
    for flag in (source_labelled, text_alternative,
                 colour_sole_encoding,
                 reduced_motion_respected):
        if type(flag) is not bool:
            return None
    if type(transition_ms) is not int or transition_ms < 0:
        return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    parts = version.split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return "refuse_unpinned_version"
    if bundle_source != "local":
        return "refuse_remote_bundle"
    if not modules or any(
            m not in DATA_VIZ_MODULES for m in modules):
        return "refuse_unregistered_module"
    if renderer == "svg" and \
            mark_count > DATA_VIZ_SVG_MAX_MARKS:
        return "refuse_svg_mark_budget"
    if not source_labelled:
        return "refuse_unlabelled_source"
    if not text_alternative:
        return "refuse_no_text_alternative"
    if colour_sole_encoding:
        return "refuse_colour_sole_encoding"
    if transition_ms > DATA_VIZ_MAX_TRANSITION_MS:
        return "refuse_transition_unbounded"
    if transition_ms > 0 and not reduced_motion_respected:
        return "refuse_reduced_motion_ignored"
    return "render"


def data_viz_may_render(**kwargs) -> bool:
    return judged_data_viz_binding(**kwargs) == "render"


# Leaflet audit (queue 132, 20261229, BSD-2-Clause, design
# learned, no code taken): ~42KB interactive map library,
# tile layers from a {z}/{x}/{y} URL template, vector layers,
# markers, GeoJSON, attribution/layer/scale controls. The
# library licence does not cover tiles or map data: tile
# terms require visible attribution and forbid bulk download
# or prefetch. Jarvis had chart/whiteboard/text-diagram
# judgements but no map authority. Stricter than upstream:
# named Space, registered tile source only (no arbitrary
# tile URL, no CDN map tiles), attribution always shown,
# zoom and marker count bounded, precise location needs
# owner approval, bulk prefetch refused, dispose planned,
# garbage reads None and never renders.


MAP_TILE_SOURCES = (
    "meta_maps", "osm_standard", "owner_tile_server",
    "offline_pack",
)
MAP_MAX_ZOOM = 19
MAP_MAX_MARKERS = 10000


def judged_map_layer(*, space_id, tile_source,
                     attribution_shown, min_zoom, max_zoom,
                     marker_count, location_precise,
                     location_approved, bulk_prefetch,
                     dispose_planned):
    if type(space_id) is not str or type(tile_source) is not str:
        return None
    if type(min_zoom) is not int or type(max_zoom) is not int \
            or type(marker_count) is not int:
        return None
    if marker_count < 0:
        return None
    for flag in (attribution_shown, location_precise,
                 location_approved, bulk_prefetch,
                 dispose_planned):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if tile_source not in MAP_TILE_SOURCES:
        return "refuse_unregistered_tile_source"
    if not attribution_shown:
        return "refuse_attribution_hidden"
    if not 0 <= min_zoom <= max_zoom <= MAP_MAX_ZOOM:
        return "refuse_zoom_out_of_bounds"
    if marker_count > MAP_MAX_MARKERS:
        return "refuse_marker_count_out_of_bounds"
    if location_precise and not location_approved:
        return "refuse_precise_location_unapproved"
    if bulk_prefetch:
        return "refuse_bulk_prefetch"
    if not dispose_planned:
        return "refuse_no_dispose_plan"
    return "render"


def map_layer_may_render(**kwargs) -> bool:
    return judged_map_layer(**kwargs) == "render"


# HyperFrames audit (queue 140, Apache-2.0 design learned):
# HTML/CSS/media plus seekable animation rendered frame by
# frame in headless Chrome and encoded with FFmpeg, same
# input same MP4. Stricter than upstream: named Space,
# registered animation runtime only, seekable and
# deterministic required, duration/fps/resolution bounded,
# remote assets and publishing need owner approval,
# renderer sandboxed with no network, garbage reads None
# and never renders.
HTML_VIDEO_RUNTIMES = (
    "gsap", "css", "lottie", "three", "anime", "waapi",
)
HTML_VIDEO_MAX_SECONDS = 600
HTML_VIDEO_MAX_FPS = 60
HTML_VIDEO_MAX_WIDTH = 3840
HTML_VIDEO_MAX_HEIGHT = 2160


def judged_html_video_render(*, space_id, runtime, seekable,
                             deterministic, duration_seconds,
                             fps, width, height, remote_assets,
                             remote_approved, sandboxed,
                             network_allowed, publish,
                             publish_approved):
    if type(space_id) is not str or type(runtime) is not str:
        return None
    if type(duration_seconds) is not int or type(fps) is not int \
            or type(width) is not int or type(height) is not int:
        return None
    if width < 0 or height < 0:
        return None
    for flag in (seekable, deterministic, remote_assets,
                 remote_approved, sandboxed, network_allowed,
                 publish, publish_approved):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if runtime not in HTML_VIDEO_RUNTIMES:
        return "refuse_unregistered_runtime"
    if not seekable:
        return "refuse_not_seekable"
    if not deterministic:
        return "refuse_not_deterministic"
    if not 1 <= duration_seconds <= HTML_VIDEO_MAX_SECONDS:
        return "refuse_duration_out_of_bounds"
    if not 1 <= fps <= HTML_VIDEO_MAX_FPS:
        return "refuse_fps_out_of_bounds"
    if not 1 <= width <= HTML_VIDEO_MAX_WIDTH \
            or not 1 <= height <= HTML_VIDEO_MAX_HEIGHT:
        return "refuse_resolution_out_of_bounds"
    if remote_assets and not remote_approved:
        return "refuse_remote_assets_unapproved"
    if not sandboxed:
        return "refuse_not_sandboxed"
    if network_allowed:
        return "refuse_network_allowed"
    if publish and not publish_approved:
        return "refuse_publish_unapproved"
    return "render"


def html_video_may_render(**kwargs) -> bool:
    return judged_html_video_render(**kwargs) == "render"


# Astryx audit (queue 144, MIT design learned): Meta design
# system in beta, 150+ accessible React 19 components, theme
# as CSS custom property overrides, dark mode, typed props,
# same docs/CLI for humans and agents, swizzle ejects source
# to own, guidance over enforcement. Stricter than upstream:
# registered component only, exact pinned version (beta API
# churn, no latest/canary/range), theme tokens only, light
# and dark both, accessible label required, invalid typed
# props refused not rendered blind, swizzle needs owner
# approval, console shape never overridden, agent docs from
# the same source, garbage reads None and never renders.
DESIGN_COMPONENTS = (
    "button", "input", "dialog", "table", "tabs", "menu",
    "toast", "card", "form", "navigation",
)


def judged_design_system_component(
        *, space_id, component, version, theme_tokens_only,
        light_mode, dark_mode, accessible_label,
        typed_props_valid, swizzle, swizzle_approved,
        overrides_shape, agent_docs_same_source):
    if type(space_id) is not str or type(component) is not str \
            or type(version) is not str:
        return None
    for flag in (theme_tokens_only, light_mode, dark_mode,
                 accessible_label, typed_props_valid, swizzle,
                 swizzle_approved, overrides_shape,
                 agent_docs_same_source):
        if type(flag) is not bool:
            return None
    if space_id.strip() in ("", "*"):
        return "refuse_unnamed_space"
    if component not in DESIGN_COMPONENTS:
        return "refuse_unregistered_component"
    pinned = version.strip()
    if pinned in ("", "*", "latest", "canary") \
            or pinned[0] in "^~><=" \
            or not pinned[0].isdigit():
        return "refuse_unpinned_version"
    if not theme_tokens_only:
        return "refuse_theme_not_tokens"
    if not light_mode or not dark_mode:
        return "refuse_single_mode"
    if not accessible_label:
        return "refuse_no_accessible_label"
    if not typed_props_valid:
        return "refuse_invalid_props_rendered"
    if overrides_shape:
        return "refuse_shape_override"
    if not agent_docs_same_source:
        return "refuse_agent_docs_diverged"
    if swizzle and not swizzle_approved:
        return "refuse_swizzle_unapproved"
    return "render"


def design_component_may_render(**kwargs) -> bool:
    return judged_design_system_component(**kwargs) == "render"
