#!/usr/bin/env python3
"""前端反漂移护栏检查（ui2 唯一前端权威）。

用法（仓库根目录执行）：
    python scripts/check_frontend_guardrails.py [all|ui2] [--strict]

- ui2  唯一前端权威必查：ui2-workbench 与 ui2-clean 双生树
       index.html 在位、manifest 引用在位且不悬空、index 本地
       引用（src/href/srcset/imagesrcset/poster/data/background/
       manifest/action/formaction/ping/meta refresh、script 开标签
       src、style 块与 style 属性及本地 CSS 的 url()/@import）
       不悬空且非空文件、manifest 图标/screenshots/shortcuts/
       file_handlers 图标与 start_url 不悬空。fix32 补：<base href>
       相对解析、srcdoc 内层引用、importmap/speculationrules/
       module import 本地目标、rel=manifest 识别（不限扩展名）、
       manifest file_handlers action/protocol_handlers/edge_side_panel/
       note_taking 页面引用、legacy 标签属性（dynsrc/lowsrc/code/
       codebase/archive/icon/profile/param movie）、CSS image-set/
       image 裸串与转义 url、style 块 @import 链内层引用。
旧 console 五项（canon/reachability/fingerprint/dom/copy）已随旧树
删除（2026-12-24 Hughes 裁定）；旧树复活由
tests/test_old_console_removed.py 守卫拦截。
退出码：0 = 全部通过；1 = 有检查失败（细节打印在 stdout）。
"""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
UI2_WORKBENCH = ROOT / "ui2-workbench"
UI2_CLEAN = ROOT / "ui2-clean"

_ATTR_VALUE = r"""(?:"([^"]*)"|'([^']*)'|([^\s>]+))"""
_REF_RE = re.compile(
    r"(?<![\w$.])(src|href|poster|data|background|manifest|action|"
    r"formaction|ping)\s*=\s*" + _ATTR_VALUE,
    re.IGNORECASE,
)
_DIR_OK_ATTRS = ("href", "action", "formaction")
_SRCSET_RE = re.compile(
    r"(?<![\w$.])(?:srcset|imagesrcset)\s*=\s*" + _ATTR_VALUE,
    re.IGNORECASE,
)
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_STYLE_BLOCK_RE = re.compile(
    r"<style\b[^>]*>(.*?)</style\s*>", re.IGNORECASE | re.DOTALL)
# 剥 script/style 内容防 JS/CSS 字符串误报，但保留开标签：
# <script src="gone.js"> 的 src 是真引用，整标签剥掉即悬空漏检。
_SCRIPT_STYLE_RE = re.compile(
    r"(<(script|style)\b[^>]*>).*?</\2\s*>", re.IGNORECASE | re.DOTALL)
_STYLE_ATTR_RE = re.compile(
    r"(?<![\w$.])style\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_BASE_TAG_RE = re.compile(r"<base\b[^>]*>", re.IGNORECASE)
_SCRIPT_BLOCK_RE = re.compile(
    r"<script\b([^>]*)>(.*?)</script\s*>", re.IGNORECASE | re.DOTALL)
_SRCDOC_RE = re.compile(
    r"(?<![\w$.])srcdoc\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
_PARAM_TAG_RE = re.compile(r"<param\b[^>]*>", re.IGNORECASE)
_LEGACY_TAG_RE = re.compile(
    r"<(applet|object|embed|menuitem|command|head|img|input)\b[^>]*>",
    re.IGNORECASE)
_LEGACY_ATTRS = {
    "applet": ("codebase", "code", "archive"),
    "object": ("codebase", "code", "archive"),
    "embed": ("codebase", "code", "archive"),
    "menuitem": ("icon",),
    "command": ("icon",),
    "head": ("profile",),
    "img": ("dynsrc", "lowsrc"),
    "input": ("dynsrc", "lowsrc"),
}
_CSS_IMAGE_SET_RE = re.compile(
    r'image-set\(\s*(?:"([^"]*)"|' + "'([^']*)')", re.IGNORECASE)
_CSS_IMAGE_RE = re.compile(
    r'(?<![\w-])image\(\s*(?:"([^"]*)"|' + "'([^']*)')", re.IGNORECASE)
_CSS_ESCAPE_RE = re.compile(r"\\([0-9a-fA-F]{1,6})(?:\r\n|[ \t\r\n\f])?")
_MODULE_IMPORT_RE = re.compile(
    r"(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)"
    r'(?:"([^"]*)"|' + "'([^']*)')")
_CSS_URL_RE = re.compile(
    r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)""", re.IGNORECASE)
_CSS_IMPORT_RE = re.compile(
    r"""@import\s+(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_SKIP_PREFIXES = ("#", "data:", "mailto:", "tel:", "javascript:", "//",
                  "blob:", "about:")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _attr_value(match: re.Match) -> str:
    return next(g for g in match.groups() if g is not None)


def _local_target(ui2: Path, ref: str,
                  base: Path | None = None) -> Path | None:
    """本地引用映射到 ui2 树内路径；外链/锚点/后端路由返回 None。"""
    ref = unescape(ref.strip())
    if not ref or ref.lower().startswith(_SKIP_PREFIXES):
        return None
    scheme = urlsplit(ref).scheme.lower()
    if scheme == "file":
        return ui2 / "__outside__"
    if scheme:
        return None
    path = unquote(urlsplit(ref).path).replace("\\", "/")
    if not path:
        return None
    if path.startswith("/ui2/"):
        path = path[len("/ui2/"):]
        base = ui2
    elif path.startswith("/"):
        return None  # 后端绝对路由不在静态树内
    target = ((base or ui2) / path).resolve()
    try:
        target.relative_to(ui2.resolve())
    except ValueError:
        return ui2 / "__outside__"  # 穿越出树即悬空
    return target


def _check_ref(problems: list[str], ui2: Path, ref: str,
               base: Path | None = None,
               label: str = "本地引用",
               allow_dir: bool = False) -> Path | None:
    target = _local_target(ui2, ref, base)
    if target is None:
        return None
    if allow_dir and target.is_dir():
        return target
    if not target.is_file():
        problems.append(f"{ui2.name} {label} 悬空：{ref}")
    elif target.stat().st_size == 0:
        problems.append(f"{ui2.name} {label} 为空文件：{ref}")
    return target


def _srcset_urls(value: str) -> list[str]:
    """srcset 候选 URL 列表；data: URI 内含逗号，按空格收尾。"""
    value = unescape(value)
    urls: list[str] = []
    i, n = 0, len(value)
    while i < n:
        while i < n and (value[i].isspace() or value[i] == ","):
            i += 1
        if i >= n:
            break
        start = i
        if value[i:i + 5].lower() == "data:":
            while i < n and not value[i].isspace():
                i += 1
            url = value[start:i].rstrip(",")
        else:
            while i < n and not value[i].isspace() and value[i] != ",":
                i += 1
            url = value[start:i]
        while i < n and value[i] != ",":  # 跳过描述符（1x/480w）
            i += 1
        if url:
            urls.append(url)
    return urls


def _css_refs(css: str) -> list[str]:
    # CSS 转义先解码：u\72l(...) 与 url(...) 同一加载语义。
    css = _CSS_ESCAPE_RE.sub(
        lambda m: chr(int(m.group(1), 16))
        if int(m.group(1), 16) <= 0x10FFFF else "\ufffd", css)
    css = re.sub(r"\\(.)", r"\1", css, flags=re.DOTALL)
    refs = [_attr_value(m) for m in _CSS_URL_RE.finditer(css)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _CSS_IMPORT_RE.finditer(css)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _CSS_IMAGE_SET_RE.finditer(css)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _CSS_IMAGE_RE.finditer(css)]
    return refs


def _tag_attrs(tag: str) -> dict[str, str]:
    attrs: dict[str, str] = {}
    for match in re.finditer(
            r"([\w:-]+)\s*=\s*" + _ATTR_VALUE, tag):
        attrs.setdefault(match.group(1).lower(),
                         next(g for g in match.groups()[1:]
                              if g is not None))
    return attrs


def _collect_html_refs(html: str, depth: int = 0):
    """index 本地引用全形（含 srcdoc 内层递归、legacy 标签属性）。

    返回 (ref, sub_base_ref, allow_dir)：code/archive 相对同标签
    codebase 解析，codebase/href/action 可指向已存在目录。
    """
    refs: list[tuple[str, str | None, bool]] = []
    if depth < 2:
        for match in _SRCDOC_RE.finditer(html):
            refs += _collect_html_refs(
                unescape(_attr_value(match)), depth + 1)
        # srcdoc 值已单独递归，剥掉防内层 src= 被主扫描报垃圾形。
        html = _SRCDOC_RE.sub('srcdoc=""', html)
    for match in _REF_RE.finditer(html):
        value = next(g for g in match.groups()[1:] if g is not None)
        refs.append((value, None,
                     match.group(1).lower() in _DIR_OK_ATTRS))
    for match in _SRCSET_RE.finditer(html):
        refs += [(url, None, False)
                 for url in _srcset_urls(_attr_value(match))]
    refs += [(url, None, False) for url in _meta_refresh_refs(html)]
    for match in _LEGACY_TAG_RE.finditer(html):
        attrs = _tag_attrs(match.group(0))
        for name in _LEGACY_ATTRS[match.group(1).lower()]:
            if not attrs.get(name):
                continue
            if name == "codebase":
                refs.append((attrs[name], None, True))
            elif name in ("code", "archive") and attrs.get("codebase"):
                refs.append((attrs[name], attrs["codebase"], False))
            else:
                refs.append((attrs[name], None, False))
    for match in _PARAM_TAG_RE.finditer(html):
        attrs = _tag_attrs(match.group(0))
        if (attrs.get("name", "").lower()
                in ("movie", "src", "data", "url", "filename")
                and attrs.get("value")):
            refs.append((attrs["value"], None, False))
    return refs


def _script_refs(problems: list[str], ui2: Path,
                 blocks: list[tuple[str, str]]) -> list[str]:
    """importmap/speculationrules/module import 的本地目标。"""
    refs: list[str] = []
    for attrs_text, content in blocks:
        stype = _tag_attrs("<script " + attrs_text + ">").get(
            "type", "").strip().lower()
        if stype in ("importmap", "speculationrules"):
            try:
                data = json.loads(content)
            except ValueError:
                problems.append(f"{ui2.name} {stype} 不是合法 JSON")
                continue
            if not isinstance(data, dict):
                problems.append(f"{ui2.name} {stype} 不是 JSON 对象")
                continue
            if stype == "importmap":
                maps = [data.get("imports")]
                scopes = data.get("scopes")
                if isinstance(scopes, dict):
                    maps += list(scopes.values())
                for mapping in maps:
                    if isinstance(mapping, dict):
                        refs += [v for v in mapping.values()
                                 if isinstance(v, str) and v]
            else:
                for key in ("prerender", "prefetch"):
                    entries = data.get(key)
                    if isinstance(entries, list):
                        for entry in entries:
                            urls = (entry.get("urls")
                                    if isinstance(entry, dict) else None)
                            if isinstance(urls, list):
                                refs += [u for u in urls
                                         if isinstance(u, str) and u]
        elif stype == "module":
            for match in _MODULE_IMPORT_RE.finditer(content):
                ref = next(g for g in match.groups() if g is not None)
                # 裸 specifier 由 importmap 解析，不在静态树内判定。
                if ref.startswith(("./", "../", "/")):
                    refs.append(ref)
    return refs


def _base_info(ui2: Path, html: str):
    """首个 <base href> 定相对解析基准（只影响其后元素，浏览器解析序）。

    返回 (base_dir, external, html_before, html_after)。base 本身
    不加载，不作悬空引用报；外链/后端绝对 base 下相对引用解析到
    树外，跳过（外链计数归 frontend_gates）。
    """
    for match in _BASE_TAG_RE.finditer(html):
        href = _tag_attrs(match.group(0)).get("href", "").strip()
        if not href:
            continue
        before, after = html[:match.start()], html[match.end():]
        ref = unescape(href)
        if ref.lower().startswith(("//", "http:", "https:")):
            return None, True, before, after
        target = _local_target(ui2, ref)
        if target is None:
            # 后端绝对路由或纯锚点：相对引用解析到树外/不变。
            return None, not ref.startswith(("#", "?")), before, after
        if target.name == "__outside__":
            return target, False, before, after
        path = urlsplit(ref).path
        return (target if path.endswith("/") else target.parent), \
            False, before, after
    return None, False, html, ""


def _meta_refresh_refs(html: str) -> list[str]:
    refs = []
    for tag in _META_TAG_RE.findall(html):
        if not re.search(r"http-equiv\s*=\s*[\"']?refresh\b", tag,
                         re.IGNORECASE):
            continue
        content = re.search(r"content\s*=\s*" + _ATTR_VALUE, tag,
                            re.IGNORECASE)
        if content:
            url = re.search(r"url\s*=\s*(.+)$", _attr_value(content),
                            re.IGNORECASE)
            if url:
                refs.append(url.group(1).strip(" \t\"'"))
    return refs


def _manifest_icon_refs(manifest: dict) -> list[tuple[str, str]]:
    """(label, src) 列表：icons/screenshots/shortcuts/file_handlers。"""
    out: list[tuple[str, str]] = []

    def add(label: str, items) -> None:
        if isinstance(items, list):
            for item in items:
                src = item.get("src") if isinstance(item, dict) else None
                if isinstance(src, str) and src:
                    out.append((label, src))

    add("manifest icon", manifest.get("icons"))
    add("manifest screenshot", manifest.get("screenshots"))
    for key in ("shortcuts", "file_handlers"):
        entries = manifest.get(key)
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict):
                    add(f"manifest {key} icon", entry.get("icons"))
    return out


def check_ui2(ui2_dir: Path | None = None) -> list[str]:
    """ui2 必查主面：入口在位 + manifest/本地资产引用不悬空。"""
    ui2 = ui2_dir if ui2_dir is not None else UI2_WORKBENCH
    index = ui2 / "index.html"
    if not index.is_file():
        return [f"{ui2.name}/index.html 不存在（唯一前端权威缺失）"]
    problems: list[str] = []
    raw = _read(index)
    if not raw.strip():
        problems.append(f"{ui2.name}/index.html 为空文件")
    no_comments = _COMMENT_RE.sub("", raw)
    style_blocks = _STYLE_BLOCK_RE.findall(no_comments)
    script_blocks = _SCRIPT_BLOCK_RE.findall(no_comments)
    html = _SCRIPT_STYLE_RE.sub(lambda m: m.group(1), no_comments)
    base_dir, base_external, html_before, html_after = \
        _base_info(ui2, html)
    doc_base = base_dir if base_dir is not None else ui2

    def check_doc_ref(ref: str, label: str = "本地引用",
                      base: Path | None = None,
                      allow_dir: bool = False,
                      after_base: bool = True):
        stripped = unescape(ref.strip())
        if (after_base and base_external
                and not stripped.startswith(("/", "#"))
                and not urlsplit(stripped).scheme):
            return None  # 相对引用已被 base 解析到树外
        return _check_ref(problems, ui2, ref,
                          base if base is not None else doc_base,
                          label, allow_dir)

    # (ref, 解析基准, allow_dir, 是否在 base 之后)
    sided_refs = [(ref, sub, allow, False)
                  for ref, sub, allow in _collect_html_refs(html_before)]
    sided_refs += [(ref, sub, allow, True)
                   for ref, sub, allow in _collect_html_refs(html_after)]
    sided_refs += [(ref, None, False, True)
                   for ref in _script_refs(problems, ui2, script_blocks)]
    manifests: list[tuple[str, Path]] = []
    for side_html, side_base in ((html_before, ui2),
                                 (html_after, doc_base)):
        for match in _LINK_TAG_RE.finditer(side_html):
            attrs = _tag_attrs(match.group(0))
            if ("manifest" in attrs.get("rel", "").lower().split()
                    and attrs.get("href")):
                manifests.append((attrs["href"], side_base))
    for ref, _sub, _allow, after_base in sided_refs:
        side_base = doc_base if after_base else ui2
        if (urlsplit(unescape(ref.strip())).path.lower()
                .endswith(".webmanifest")
                and (ref, side_base) not in manifests):
            manifests.append((ref, side_base))
    if not manifests:
        problems.append(f"{ui2.name} index.html 无 manifest 引用")
    css_queue: list[Path] = []
    for ref, sub_base, allow_dir, after_base in sided_refs:
        base = doc_base if after_base else ui2
        if sub_base:
            sub_target = _local_target(ui2, sub_base, base)
            if sub_target is not None:
                base = (sub_target if urlsplit(sub_base).path
                        .endswith("/") else sub_target.parent)
        target = check_doc_ref(ref, base=base, allow_dir=allow_dir,
                               after_base=after_base)
        if (target is not None and target.is_file()
                and target.suffix.lower() == ".css"):
            css_queue.append(target)
    css_texts = [(css, doc_base) for css in style_blocks]
    css_texts += [(_attr_value(m), doc_base)
                  for m in _STYLE_ATTR_RE.finditer(html)]
    for css, base in css_texts:
        for ref in _css_refs(css):
            target = check_doc_ref(ref, "CSS 本地引用")
            if (target is not None and target.is_file()
                    and target.suffix.lower() == ".css"):
                css_queue.append(target)
    seen_css: set[Path] = set()
    while css_queue:
        css_file = css_queue.pop()
        if css_file in seen_css:
            continue
        seen_css.add(css_file)
        for ref in _css_refs(_read(css_file)):
            target = _check_ref(problems, ui2, ref, css_file.parent,
                                "CSS 本地引用")
            if (target is not None and target.is_file()
                    and target.suffix.lower() == ".css"):
                css_queue.append(target)
    for ref, manifest_base in manifests:
        target = _local_target(ui2, ref, manifest_base)
        if target is None or not target.is_file():
            continue  # 已在上面报悬空
        try:
            manifest = json.loads(_read(target))
        except ValueError:
            problems.append(f"{ui2.name} manifest 不是合法 JSON：{ref}")
            continue
        if not isinstance(manifest, dict):
            problems.append(f"{ui2.name} manifest 不是 JSON 对象：{ref}")
            continue
        icons = manifest.get("icons")
        if not isinstance(icons, list) or not icons:
            problems.append(f"{ui2.name} manifest 无 icons：{ref}")
        for label, src in _manifest_icon_refs(manifest):
            _check_ref(problems, ui2, src, target.parent, label)
        page_refs = [(key, manifest.get(key))
                     for key in ("start_url", "scope")]
        shortcuts = manifest.get("shortcuts")
        if isinstance(shortcuts, list):
            page_refs += [("shortcut url", entry.get("url"))
                          for entry in shortcuts
                          if isinstance(entry, dict)]
        share = manifest.get("share_target")
        if isinstance(share, dict):
            page_refs.append(("share_target action", share.get("action")))
        handlers = manifest.get("protocol_handlers")
        if isinstance(handlers, list):
            page_refs += [("protocol_handler url",
                           entry["url"].replace("%s", "x"))
                          for entry in handlers
                          if isinstance(entry, dict)
                          and isinstance(entry.get("url"), str)]
        file_handlers = manifest.get("file_handlers")
        if isinstance(file_handlers, list):
            page_refs += [("file_handler action", entry.get("action"))
                          for entry in file_handlers
                          if isinstance(entry, dict)]
        side_panel = manifest.get("edge_side_panel")
        if isinstance(side_panel, dict):
            page_refs.append(("edge_side_panel default_path",
                              side_panel.get("default_path")))
        note_taking = manifest.get("note_taking")
        if isinstance(note_taking, dict):
            page_refs.append(("note_taking new_note_url",
                              note_taking.get("new_note_url")))
        for key, value in page_refs:
            if isinstance(value, str) and value:
                target2 = _local_target(ui2, value, target.parent)
                if target2 is not None and not (
                        target2.is_dir()
                        or (target2.is_file()
                            and target2.stat().st_size > 0)):
                    problems.append(
                        f"{ui2.name} manifest {key} 悬空：{value}")
    return problems


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    which = args[0] if args else "all"
    if which not in ("all", "ui2"):
        print(f"[ui2] 未知检查项 {which}（旧 console 项已删除）")
        return 1
    problems = check_ui2(UI2_WORKBENCH) + check_ui2(UI2_CLEAN)
    for problem in problems:
        print(f"[ui2] {problem}")
    print(f"[ui2] {'FAIL' if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
