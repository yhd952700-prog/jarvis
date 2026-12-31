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
       image 裸串与转义 url、style 块 @import 链内层引用。fix33 补：
       inline script 本地加载目标（Worker/SharedWorker、serviceWorker
       register、worklet addModule、动态 import 字面与模板字面、
       new URL+import.meta.url）、meta 分享图（og/twitter/TileImage）、
       JSON-LD image/logo、SMIL animate/set href 目标。fix34 补：
       meta 分享媒体（og:video/audio、twitter:player）、
       msapplication-config、itemprop 媒体、inline script 本地
       导航/加载目标（location 赋值与 assign/replace、window.open、
       .src/.href 赋值、setAttribute src/href、document.write
       内层标记引用）。fix35 补：inline 事件处理属性（on*）与
       javascript: URL 内 JS 目标、赋值/setAttribute/setAttributeNS/
       括号赋值/Reflect.set 的 poster/srcset/action 等引用属性、
       FontFace/Audio/importScripts 字面目标、location/window
       括号调用、JSON-LD 媒体键（contentUrl/thumbnailUrl 等）、
       importmap integrity 键、msapplication-task/notification、
       archive 逗号列逐项、param archive/code、manifest widgets
       template/data/icons。fix36 补：attributionsrc 属性与 JS
       赋值、applet object、object classid、embed pluginspage/
       pluginurl、param source/object、msapplication-badge
       polling-uri 与 starturl、JSON-LD downloadUrl/installUrl、
       AMD require/define 依赖与 System.import 字面目标、
       ping/archive/classid 等引用属性 JS 赋值。fix37 补：
       JS 标记串目标（insertAdjacentHTML/innerHTML/outerHTML
       赋值/DOMParser）、registerProtocolHandler 与
       PresentationRequest 页面、Notification/showNotification
       icon/image/badge、cache.add/addAll 与 precacheAndRoute
       预缓存、按名脚本加载器（importShim/getScript/loadjs/
       $script/loadScript/head.load/Modernizr.load/$LAB.script/
       yepnope/Basket.require）、pdfjsLib.getDocument 与
       hls.loadSource、JSON-LD @context、SMIL animate 全引用
       属性、param base、manifest side_panel 与
       serviceworker.src。fix38 补：CSS-in-JS（style 赋值/
       cssText/setProperty/setAttribute style/animate 关键帧/
       replaceSync）、标记串括号与 Reflect 赋值及
       createContextualFragment、逻辑赋值（||=/&&=/??=）、
       optional chaining、self/top/parent.open、括号与方括号
       构造器（Worker/Audio/Notification/FontFace/
       PresentationRequest）与 Reflect.construct、
       Object/Reflect.defineProperty 值、方括号与反引号
       setAttribute、import.meta.resolve/require.resolve、
       new URL 其他 base、Response.redirect/clients.openWindow/
       client.navigate/navigator.share url、template script
       标记、param href/image/jnlp_href 等、itemprop
       logo/downloadUrl 等、SVG 呈现属性 url()、JSON-LD
       url/target/urlTemplate/@id。fix39 补：DOM 标记写入
       （setHTML/setHTMLUnsafe/parseHTMLUnsafe/execCommand
       insertHTML/srcdoc 赋值与 setAttribute/jQuery 标记方法/
       $.parseHTML/lit html`` 模板）、Object.assign 与 jQuery
       attr/prop/css setter、样式表 JS（insertRule/addRule/
       sheet.replace/registerProperty/KeyframeEffect/方括号
       setProperty）、meta 应用链接（og:url/twitter:url/al:*/ 
       apple-itunes-app app-argument/itemprop url/sameAs）、
       param pluginurl/splashscreensource/valuetype=ref、懒加载
       data-bg/original/lazy/image/thumb/video/download 等、
       JSON-LD sameAs/documentation/license 等与媒体嵌套递归、
       按名资产加载器（lottie/Rive/Howl/PDFObject/swfobject/
       Unity/Phaser/PIXI/TextureLoader/CreateJS/videojs/
       jwplayer/dash/shaka/workbox loadModule/System 与
       RequireJS config）、PaymentRequest supportedMethods/
       FedCM configURL/FederatedCredential provider、open 的
       call/apply/bind/Reflect.apply、manifest developer/
       homepage_url/related_applications。fix40 补：ping
       列表逐项、data-url/bgset/zoom-image/large 等与
       Stimulus url-value、MathML altimg/glyphRef/
       definitionURL、embed qtsrc、DOCTYPE SYSTEM/PUBLIC
       外部 DTD、meta thumbnail/image/url/pin:media/
       music:song/twitter:app:url、按名资产加载器
       （Babylon SceneLoader/Tone/Clappr/Vimeo/flv.js/
       mpegts/APlayer/WaveSurfer/map setStyle 与 Map
       style/Leaflet icon 与 overlay/OpenLayers XYZ 与
       Icon/Cesium DataSource 与 Model/TensorFlow.js/
       ONNX Runtime/vegaEmbed/jwplayer load/video.js
       sources/backgroundFetch/addToCacheList/require 与
       SystemJS config）、JSON-LD thumbnail/icon/
       serviceUrl/isBasedOn/relatedLink 等、manifest
       扩展键（background/content_scripts/
       web_accessible_resources/action/options/devtools/
       sandbox/chrome_url_overrides/rule_resources/
       managed_schema/nacl/plugins/app launch）与
       tab_strip new_tab_button。fix42 补：入口/配置形
       （RequireJS data-main 入口、SSI include file/
       virtual、Stimulus src/image/file 等 *-value）、
       JS 配置赋值（workerSrc/wasmBinaryFile/
       mainScriptUrlOrBlob 赋值与对象形、Monaco
       getWorkerUrl 返回字面）、遗留安装/导航形
       （AddSearchProvider/mozApps.install/
       registerContentHandler/sidebar addPanel 与
       addSearchEngine/InstallTrigger/chrome.webstore/
       loadOverlay/openDialog）与 Turbo.visit/
       htmx.ajax/InAppBrowser.open/openExternal/
       showModalDialog 本地目标、manifest 余键
       （sidebar_action/theme images/user_scripts/
       dictionaries/default_locale 语言包/
       chrome_settings_overrides/input_components/
       file_browser_handlers/webview partitions/
       languages chrome_resources）。fetch 相对
       目标与后端 API 不可分，不在此门判定。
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
    r"(?<![\w$.])(attributionsrc|src|href|poster|data|background|"
    r"manifest|action|"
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
    "applet": ("codebase", "code", "archive", "object"),
    "object": ("codebase", "code", "archive", "classid"),
    "embed": ("codebase", "code", "archive", "pluginspage",
              "pluginurl", "qtsrc"),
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
# inline script 本地加载目标：字面/无插值模板字面才可静态判定。
_LITERAL = r"""(?:"([^"]*)"|'([^']*)'|`([^`$]*)`)"""
def _ctor(name: str) -> str:
    """构造器名全形：裸/限定/括号/方括号（new (window.Worker) 等）。"""
    return (r"(?:\(\s*(?:[\w$]+\.)?" + name + r"\s*\)"
            + r"|(?:[\w$]+\.)?" + name
            + r"|[\w$]+\[\s*[\"']" + name + r"[\"']\s*\])")


_SCRIPT_LOAD_RE = re.compile(
    r"(?:new\s+" + _ctor(r"(?:Shared)?Worker")
    + r"|serviceWorker\s*(?:\.\s*register"
    r"|\[\s*[\"']register[\"']\s*\])"
    r"|\baddModule)\s*\(\s*" + _LITERAL)
_DYN_IMPORT_RE = re.compile(r"\bimport\s*\(\s*" + _LITERAL)
_NEW_URL_RE = re.compile(
    r"new\s+URL\s*\(\s*" + _LITERAL
    + r"\s*,\s*(?:import\.meta\.url|document\.baseURI"
    r"|document\.URL|location\.href|window\.location(?:\.href)?"
    r"|location)\s*\)")
_RESOLVE_RE = re.compile(
    r"(?:\bimport\.meta\.resolve|\brequire\.resolve)"
    r"\s*\(\s*" + _LITERAL)
_SCRIPT_NAV_RE = re.compile(
    r"(?:\blocation(?:\s*\.\s*href)?\s*(?:\|\||&&|\?\?)?=(?!=)"
    r"|\blocation\s*\.\s*(?:assign|replace)\s*\("
    r"|\blocation\s*\[\s*[\"'](?:assign|replace)[\"']\s*\]\s*\("
    r"|\bwindow\s*\.\s*open\s*\("
    r"|\bwindow\s*\[\s*[\"']open[\"']\s*\]\s*\("
    r"|\b(?:self|top|parent|globalThis)\s*\.\s*open\s*\("
    r"|\b(?:self|top|parent|globalThis)\s*\[\s*[\"']open[\"']\s*\]\s*\("
    r"|(?<![\w$.])open\s*\()"
    r"\s*" + _LITERAL)
_REF_PROPS = ("src|href|poster|srcset|imagesrcset|action|formaction|"
              "data|background|manifest|codebase|dynsrc|lowsrc|ping|"
              "attributionsrc|archive|classid|pluginspage|pluginurl")
_SCRIPT_ASSIGN_RE = re.compile(
    r"\.\s*(" + _REF_PROPS + r")\s*(?:\|\||&&|\?\?)?=(?!=)\s*"
    + _LITERAL)
_SCRIPT_BRACKET_ASSIGN_RE = re.compile(
    r"\[\s*[\"'`](" + _REF_PROPS + r")[\"'`]\s*\]"
    r"\s*(?:\|\||&&|\?\?)?=(?!=)\s*" + _LITERAL)
_SCRIPT_SETATTR_RE = re.compile(
    r"(?:\.\s*setAttribute(?:NS\s*\(\s*[^,()]+,|\s*\()"
    r"|\[\s*[\"']setAttribute(NS)?[\"']\s*\]\s*\("
    r"(?:\s*[^,()]+,)?)\s*"
    r"[\"'`](?:[\w-]+:)?(" + _REF_PROPS + r"|style)[\"'`]\s*,\s*"
    + _LITERAL + r"\s*\)", re.IGNORECASE)
_REFLECT_SET_RE = re.compile(
    r"\bReflect\s*\.\s*set\s*\(\s*[^,()]+,\s*"
    r"[\"'`](" + _REF_PROPS + r")[\"'`]\s*,\s*" + _LITERAL + r"\s*\)")
_DEFINE_PROP_RE = re.compile(
    r"\b(?:Object|Reflect)\s*\.\s*defineProperty\s*\(\s*[^,()]+,\s*"
    r"[\"'`](?:[\w-]+:)?(" + _REF_PROPS + r")[\"'`]\s*,\s*"
    r"\{[^;]{0,200}?\bvalue\s*:\s*" + _LITERAL)
_DEFINE_PROPS_RE = re.compile(
    r"\bObject\s*\.\s*defineProperties\s*\(\s*[^,()]+,\s*"
    r"\{([^;]{0,600}?)\}\s*\)")
_DEFINE_PROPS_ENTRY_RE = re.compile(
    r"(?:[\"'`](?:[\w-]+:)?(" + _REF_PROPS + r")[\"'`]"
    r"|\b(" + _REF_PROPS + r"))\s*:\s*\{[^}]{0,200}?"
    r"\bvalue\s*:\s*" + _LITERAL)
_STYLE_ASSIGN_RE = re.compile(
    r"\.\s*style(?:\s*\.\s*\w+|\s*\[\s*[\"'`][\w-]+[\"'`]\s*\])"
    r"\s*(?:\|\||&&|\?\?)?=(?!=)\s*" + _LITERAL)
_SET_PROPERTY_RE = re.compile(
    r"(?:\.\s*setProperty|\[\s*[\"']setProperty[\"']\s*\])"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_ANIMATE_RE = re.compile(r"\.\s*animate\s*\(")
_REPLACE_SYNC_RE = re.compile(
    r"\.\s*replaceSync\s*\(\s*" + _LITERAL)
_SHARE_RE = re.compile(
    r"\bnavigator\s*\.\s*share\s*\(\s*\{[^;]{0,300}?"
    r"\burl\s*:\s*" + _LITERAL)
_NAV_CALL_RE = re.compile(
    r"(?:\bResponse\s*\.\s*redirect"
    r"|\bclients\s*\.\s*openWindow"
    r"|\bclient\s*\.\s*navigate"
    r"|\bnavigation\s*\.\s*navigate)\s*\(\s*" + _LITERAL)
_REFLECT_CONSTRUCT_RE = re.compile(
    r"\bReflect\s*\.\s*construct\s*\(\s*(?:[\w$]+\.)?"
    r"(?:Shared)?(?:Worker|Audio|PresentationRequest)\s*,\s*"
    r"\[\s*" + _LITERAL)
_HANDLER_RE = re.compile(r"\bon\w+\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
_FONTFACE_RE = re.compile(
    r"new\s+" + _ctor("FontFace") + r"\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_AUDIO_RE = re.compile(
    r"new\s+" + _ctor("Audio") + r"\s*\(\s*" + _LITERAL)
_IMPORT_SCRIPTS_RE = re.compile(r"\bimportScripts\s*\(([^)]*)\)")
_AMD_DEPS_RE = re.compile(
    r"\b(?:require|requirejs|define)\s*\(\s*"
    r"(?:[\"'][^\"']*[\"']\s*,\s*)?\[([^\]]*)\]")
_AMD_SINGLE_RE = re.compile(
    r"(?:\b(?:require|requirejs)\s*\(|\bSystem\s*\.\s*import\s*\()"
    r"\s*" + _LITERAL)
_LITERAL_FIND_RE = re.compile(_LITERAL)
_MARKUP_ASSIGN_RE = re.compile(
    r"(?:\.\s*(?:innerHTML|outerHTML)"
    r"|\[\s*[\"'`](?:innerHTML|outerHTML)[\"'`]\s*\]"
    r"|\bReflect\s*\.\s*set\s*\(\s*[^,()]+,\s*"
    r"[\"'`](?:innerHTML|outerHTML)[\"'`]\s*,)"
    r"\s*(?:\+|\|\||&&|\?\?)?=(?!=)\s*"
    r"(?:\"((?:\\.|[^\"\\])*)\""
    r"|'((?:\\.|[^'\\])*)'"
    r"|`([^`$]*)`)")
_INSERT_HTML_RE = re.compile(
    r"(?:\.\s*insertAdjacentHTML"
    r"|\[\s*[\"']insertAdjacentHTML[\"']\s*\])\s*\(\s*" + _LITERAL
    + r"\s*,\s*"
    r"(?:\"((?:\\.|[^\"\\])*)\""
    r"|'((?:\\.|[^'\\])*)'"
    r"|`([^`$]*)`)")
_PARSE_FROM_STRING_RE = re.compile(
    r"(?:\.\s*(?:parseFromString|createContextualFragment)"
    r"|\[\s*[\"'](?:parseFromString|createContextualFragment)[\"']"
    r"\s*\])\s*\(\s*"
    r"(?:\"((?:\\.|[^\"\\])*)\""
    r"|'((?:\\.|[^'\\])*)'"
    r"|`([^`$]*)`)")
_PROTOCOL_HANDLER_RE = re.compile(
    r"\bregisterProtocolHandler\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_PRESENTATION_RE = re.compile(
    r"new\s+" + _ctor("PresentationRequest") + r"\s*\(\s*"
    r"(?:\[([^\]]*)\]|" + _LITERAL + r")")
_NOTIFICATION_RE = re.compile(
    r"(?:new\s+" + _ctor("Notification")
    + r"|\.\s*showNotification)\s*\([^;]{0,300}?"
    r"\b(?:icon|image|badge)\s*:\s*" + _LITERAL)
_CACHE_ADD_RE = re.compile(
    r"\b\w*[Cc]ache\w*\s*\.\s*add\s*\(\s*" + _LITERAL)
_CACHE_ADDALL_RE = re.compile(r"\.\s*addAll\s*\(\s*\[([^\]]*)\]")
_PRECACHE_RE = re.compile(
    r"\b(?:precacheAndRoute|addToCacheList)"
    r"\s*\(\s*\[([^\]]*)\]")
_URL_PROP_RE = re.compile(r"\burl\s*:\s*" + _LITERAL)
_LOADER_CALL_RE = re.compile(
    r"(?:\bimportShim|\bloadjs|\$script|\bloadScript"
    r"|\bhead\s*\.\s*load|\bModernizr\s*\.\s*load"
    r"|\$LAB\s*\.\s*script"
    r"|(?:\$|\bjQuery)\s*\.\s*getScript)"
    r"\s*\(\s*(?:\[([^\]]*)\]|" + _LITERAL + r")")
_YEPNOPE_RE = re.compile(
    r"\byepnope\s*\(\s*\{[^;]{0,300}?"
    r"\b(?:load|complete)\s*:\s*"
    r"(?:\[([^\]]*)\]|" + _LITERAL + r")")
_BASKET_RE = re.compile(
    r"\bBasket\s*\.\s*require\s*\(\s*\{[^;]{0,300}?"
    r"\burl\s*:\s*" + _LITERAL)
_PDFJS_RE = re.compile(
    r"\bpdfjsLib\s*\.\s*getDocument\s*\(\s*"
    r"(?:\{[^;]{0,300}?\burl\s*:\s*)?" + _LITERAL)
_HLS_RE = re.compile(r"\.\s*loadSource\s*\(\s*" + _LITERAL)
_DOC_WRITE_RE = re.compile(
    r"\bdocument\s*(?:\.\s*write(?:ln)?"
    r"|\[\s*[\"']write(?:ln)?[\"']\s*\])\s*\(\s*"
    r"(?:\"((?:\\.|[^\"\\])*)\""
    r"|'((?:\\.|[^'\\])*)'"
    r"|`([^`$]*)`)")
_REFLECT_MARKUP_RE = re.compile(
    r"\bReflect\s*\.\s*set\s*\(\s*[^,()]+,\s*"
    r"[\"'`](?:innerHTML|outerHTML)[\"'`]\s*,\s*"
    r"(?:\"((?:\\.|[^\"\\])*)\""
    r"|'((?:\\.|[^'\\])*)'"
    r"|`([^`$]*)`)")
_MARKUP_LITERAL = (r"(?:\"((?:\\.|[^\"\\])*)\""
                   r"|'((?:\\.|[^'\\])*)'"
                   r"|`([^`$]*)`)")
_SET_HTML_RE = re.compile(
    r"(?:\.\s*(?:setHTML|setHTMLUnsafe|parseHTMLUnsafe)"
    r"|\[\s*[\"'](?:setHTML|setHTMLUnsafe|parseHTMLUnsafe)"
    r"[\"']\s*\])\s*\(\s*" + _MARKUP_LITERAL)
_EXEC_INSERT_HTML_RE = re.compile(
    r"\bexecCommand\s*\(\s*[\"']insertHTML[\"']\s*,"
    r"\s*[^,()]+,\s*" + _MARKUP_LITERAL)
_SRCDOC_ASSIGN_RE = re.compile(
    r"(?:\.\s*srcdoc|\[\s*[\"'`]srcdoc[\"'`]\s*\])"
    r"\s*(?:\|\||&&|\?\?)?=(?!=)\s*" + _MARKUP_LITERAL)
_SETATTR_SRCDOC_RE = re.compile(
    r"\.\s*setAttribute\s*\(\s*[\"'`]srcdoc[\"'`]\s*,\s*"
    + _MARKUP_LITERAL + r"\s*\)", re.IGNORECASE)
_JQUERY_MARKUP_RE = re.compile(
    r"\.\s*(?:html|append|prepend|before|after|replaceWith"
    r"|wrap|wrapAll|wrapInner)\s*\(\s*" + _MARKUP_LITERAL)
_PARSE_HTML_RE = re.compile(
    r"(?:\$|\bjQuery)\s*\.\s*parseHTML\s*\(\s*"
    + _MARKUP_LITERAL)
_LIT_TEMPLATE_RE = re.compile(r"\b(?:html|svg)\s*`([^`]*)`")
_OBJECT_ASSIGN_RE = re.compile(
    r"\bObject\s*\.\s*assign\s*\(\s*([^,()]+?)\s*,\s*"
    r"\{([^;]{0,600}?)\}\s*\)")
_OBJECT_ENTRY_RE = re.compile(
    r"(?:[\"'`](\w+)[\"'`]|\b(\w+))\s*:\s*" + _LITERAL)
_JQUERY_ATTR_RE = re.compile(
    r"\.\s*(?:attr|prop)\s*\(\s*[\"'`](" + _REF_PROPS
    + r")[\"'`]\s*,\s*" + _LITERAL + r"\s*\)")
_JQUERY_ATTR_OBJ_RE = re.compile(
    r"\.\s*(?:attr|prop)\s*\(\s*\{([^;]{0,400}?)\}\s*\)")
_JQUERY_CSS_RE = re.compile(
    r"\.\s*css\s*\(\s*" + _LITERAL + r"\s*,\s*"
    + _LITERAL + r"\s*\)")
_JQUERY_CSS_OBJ_RE = re.compile(
    r"\.\s*css\s*\(\s*\{([^;]{0,400}?)\}\s*\)")
_INSERT_RULE_RE = re.compile(
    r"\.\s*insertRule\s*\(\s*" + _LITERAL)
_ADD_RULE_RE = re.compile(
    r"\.\s*addRule\s*\(\s*" + _LITERAL + r"\s*,\s*"
    + _LITERAL)
_SHEET_REPLACE_RE = re.compile(
    r"\b\w*[Ss]heet\w*\s*\.\s*replace\s*\(\s*" + _LITERAL)
_REGISTER_PROP_RE = re.compile(
    r"\bregisterProperty\s*\(\s*\{[^;]{0,400}?"
    r"\binitialValue\s*:\s*" + _LITERAL)
_KEYFRAME_EFFECT_RE = re.compile(r"\bKeyframeEffect\s*\(")
_LOTTIE_RE = re.compile(
    r"\bloadAnimation\s*\(\s*\{[^;]{0,300}?"
    r"\bpath\s*:\s*" + _LITERAL)
_RIVE_RE = re.compile(
    r"\bnew\s+Rive\s*\(\s*\{[^;]{0,300}?"
    r"\bsrc\s*:\s*" + _LITERAL)
_HOWL_RE = re.compile(
    r"\bnew\s+Howl\s*\(\s*\{[^;]{0,300}?"
    r"\bsrc\s*:\s*(?:\[([^\]]*)\]|" + _LITERAL + r")")
_PDFOBJECT_RE = re.compile(
    r"\bPDFObject\s*\.\s*embed\s*\(\s*" + _LITERAL)
_SWFOBJECT_RE = re.compile(r"\bembedSWF\s*\(\s*" + _LITERAL)
_UNITY_RE = re.compile(
    r"(?:\bcreateUnityInstance|\bUnityLoader\s*\.\s*instantiate)"
    r"\s*\([^;]{0,600}?\b(?:dataUrl|frameworkUrl|codeUrl"
    r"|streamingAssetsUrl)\s*:\s*" + _LITERAL)
_PHASER_LOAD_RE = re.compile(
    r"\.\s*load\s*\.\s*(?:image|audio|atlas|atlasXML"
    r"|spritesheet|tilemapTiledJSON|tilemapCSV|bitmapFont|svg"
    r"|video|htmlTexture|plugin|script|pack|multiatlas"
    r"|aseprite|glsl|text|json|xml|binary|html|css"
    r"|animation|sceneFile|scenePlugin)\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_PIXI_ASSETS_RE = re.compile(
    r"\bAssets\s*\.\s*load\s*\(\s*"
    r"(?:\[([^\]]*)\]|" + _LITERAL + r")")
_LOADER_LOAD_RE = re.compile(
    r"\b\w*Loader\s*\(\s*\)\s*\.\s*load\s*\(\s*"
    + _LITERAL)
_LOAD_FILE_RE = re.compile(
    r"\.\s*loadFile\s*\(\s*"
    r"(?:\{[^;]{0,200}?\bsrc\s*:\s*)?" + _LITERAL)
_LOAD_MANIFEST_RE = re.compile(
    r"\.\s*loadManifest\s*\(\s*\[([^\]]*)\]")
_SRC_PROP_RE = re.compile(r"\bsrc\s*:\s*" + _LITERAL)
_PLAYER_SRC_RE = re.compile(
    r"\.\s*src\s*\(\s*\{[^;]{0,200}?"
    r"\bsrc\s*:\s*" + _LITERAL)
_JWPLAYER_RE = re.compile(
    r"\bjwplayer\s*\([^)]*\)\s*\.\s*(?:setup|load)\s*\(\s*"
    r"\{[^;]{0,400}?\bfile\s*:\s*" + _LITERAL)
_DASH_INIT_RE = re.compile(
    r"\b\w*[Dd]ash\w*\s*\.\s*initialize\s*\(\s*"
    r"[^,()]+,\s*" + _LITERAL)
_SHAKA_LOAD_RE = re.compile(
    r"\b\w*[Ss]haka\w*\s*\.\s*load\s*\(\s*" + _LITERAL)
_LOAD_MODULE_RE = re.compile(r"\bloadModule\s*\(\s*" + _LITERAL)
_SYSTEM_CONFIG_RE = re.compile(
    r"\bSystem(?:JS)?\s*\.\s*config\s*\(\s*"
    r"\{([^;]{0,800}?)\}\s*\)")
_REQUIREJS_CONFIG_RE = re.compile(
    r"\b(?:requirejs|require)\s*\.\s*config\s*\(\s*"
    r"\{([^;]{0,800}?)\}\s*\)")
_CONFIG_MAP_RE = re.compile(
    r"\b(?:map|paths)\s*:\s*\{([^}]*)\}")
_PAYMENT_RE = re.compile(
    r"\bsupportedMethods\s*:\s*" + _LITERAL)
_FEDCM_RE = re.compile(r"\bconfigURL\s*:\s*" + _LITERAL)
_FEDERATED_RE = re.compile(
    r"\bnew\s+FederatedCredential\s*\(\s*\{[^;]{0,300}?"
    r"\bprovider\s*:\s*" + _LITERAL)
_OPEN_INDIRECT_RE = re.compile(
    r"(?:(?:\bwindow\s*\.\s*open|(?<![\w$.])open)"
    r"\s*\.\s*(?:call|apply|bind)\s*\(\s*[^,()]+,\s*"
    r"(?:\[\s*)?"
    r"|\bReflect\s*\.\s*apply\s*\(\s*"
    r"(?:window\s*\.\s*)?open\s*,\s*[^,()]+,\s*\[\s*)"
    + _LITERAL)
_SCENE_IMPORT_RE = re.compile(
    r"\bSceneLoader\s*\.\s*ImportMesh(?:Async)?\s*\(\s*"
    r"(?:\[[^\]]*\]|" + _LITERAL + r")\s*,\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_SCENE_APPEND_RE = re.compile(
    r"\bSceneLoader\s*\.\s*(?:Append|Load)(?:Async)?\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_TONE_DIRECT_RE = re.compile(
    r"\bnew\s+Tone\s*\.\s*(?:Player|Buffer|GrainPlayer|"
    r"Sampler|MultiSampler)\s*\(\s*" + _LITERAL)
_TONE_URL_RE = re.compile(
    r"\bnew\s+Tone\s*\.\s*\w+\s*\(\s*\{[^;]{0,300}?"
    r"\burl\s*:\s*" + _LITERAL)
_TONE_URLS_RE = re.compile(
    r"\bnew\s+Tone\s*\.\s*(?:Sampler|MultiSampler)\s*\(\s*"
    r"\{[^;]{0,400}?\burls\s*:\s*\{([^}]*)\}")
_CLAPPR_RE = re.compile(
    r"\bnew\s+Clappr\s*\.\s*Player\s*\(\s*\{[^;]{0,300}?"
    r"\bsource\s*:\s*" + _LITERAL)
_VIMEO_RE = re.compile(
    r"\bnew\s+Vimeo\s*\.\s*Player\s*\([^;]{0,300}?"
    r"\burl\s*:\s*" + _LITERAL)
_FLV_RE = re.compile(
    r"\b(?:flvjs|mpegts)\s*\.\s*createPlayer\s*\(\s*"
    r"\{[^;]{0,300}?\burl\s*:\s*" + _LITERAL)
_APLAYER_RE = re.compile(r"\bnew\s+APlayer\s*\(")
_WAVESURFER_RE = re.compile(
    r"\bWaveSurfer\s*\.\s*create\s*\(\s*\{[^;]{0,300}?"
    r"\burl\s*:\s*" + _LITERAL)
_MAP_STYLE_RE = re.compile(r"\.\s*setStyle\s*\(\s*" + _LITERAL)
_MAP_CTOR_RE = re.compile(
    r"\bnew\s+(?:maplibregl|mapboxgl)\s*\.\s*Map\s*\(\s*"
    r"\{[^;]{0,400}?\bstyle\s*:\s*" + _LITERAL)
_LEAFLET_ICON_RE = re.compile(r"\bL\s*\.\s*icon\s*\(")
_LEAFLET_OVERLAY_RE = re.compile(
    r"\bL\s*\.\s*(?:imageOverlay|videoOverlay|svgOverlay)"
    r"\s*\(\s*" + _LITERAL)
_OL_URL_RE = re.compile(
    r"\bnew\s+ol\s*\.\s*source\s*\.\s*(?:XYZ|TileImage|"
    r"ImageStatic|WMTS|TileWMS|ImageWMS|VectorTile|GeoTIFF)"
    r"\s*\(\s*\{[^;]{0,300}?\burl\s*:\s*" + _LITERAL)
_OL_ICON_RE = re.compile(
    r"\bnew\s+ol\s*\.\s*style\s*\.\s*Icon\s*\(\s*"
    r"\{[^;]{0,300}?\bsrc\s*:\s*" + _LITERAL)
_CESIUM_LOAD_RE = re.compile(
    r"\bCesium\s*\.\s*(?:GeoJsonDataSource|KmlDataSource|"
    r"CzmlDataSource)\s*\.\s*load\s*\(\s*" + _LITERAL)
_CESIUM_URL_RE = re.compile(
    r"(?:\bnew\s+Cesium\s*\.\s*(?:UrlTemplateImageryProvider|"
    r"SingleTileImageryProvider|WebMapServiceImageryProvider|"
    r"WebMapTileServiceImageryProvider|ArcGisMapServerImageryProvider|"
    r"BingMapsImageryProvider|GoogleEarthEnterpriseImageryProvider|"
    r"MapboxImageryProvider|MapboxStyleImageryProvider|"
    r"OpenStreetMapImageryProvider|TileMapServiceImageryProvider)"
    r"|\bCesium\s*\.\s*Model\s*\.\s*fromGltf(?:Async)?)"
    r"\s*\(\s*\{[^;]{0,300}?\burl\s*:\s*" + _LITERAL)
_TF_RE = re.compile(
    r"\btf\s*\.\s*load(?:Layers|Graph)Model\s*\(\s*"
    + _LITERAL)
_ORT_RE = re.compile(
    r"\bInferenceSession\s*\.\s*create\s*\(\s*" + _LITERAL)
_VEGA_RE = re.compile(
    r"\bvegaEmbed\s*\(\s*[^,()]+,\s*" + _LITERAL)
_VIDEOJS_RE = re.compile(
    r"\bvideojs\s*\([^;]{0,600}?\bsources\s*:\s*"
    r"\[([^\]]*)\]")
_BGFETCH_RE = re.compile(
    r"\bbackgroundFetch\s*\.\s*fetch\s*\(\s*[^,()]+,\s*"
    r"(?:\[([^\]]*)\]|" + _LITERAL + r")")
_ADDTOCACHE_RE = re.compile(
    r"\baddToCacheList\s*\(\s*\[([^\]]*)\]")
_DATA_REF_RE = re.compile(
    r"(?<![\w$.])data-(?:bg|original|lazy|image|thumb"
    r"|thumbnail|video|audio|download|file|url|zoom-image"
    r"|large|full|retina|hd)\s*=\s*"
    + _ATTR_VALUE, re.IGNORECASE)
_DATA_BGSET_RE = re.compile(
    r"(?<![\w$.])data-bgset\s*=\s*" + _ATTR_VALUE,
    re.IGNORECASE)
_STIMULUS_URL_RE = re.compile(
    r"(?<![\w$.])data-[\w-]+-url-value\s*=\s*"
    + _ATTR_VALUE, re.IGNORECASE)
# fix42 入口/配置形：RequireJS data-main 是入口模块（无扩展名
# 加载器补 .js）；Stimulus 值名以 src/image/file/href/poster/
# icon/video/audio/download 结尾者为文件值；SSI include 在
# 注释形里，check_ui2 剥注释前单独扫 raw。
_DATA_MAIN_RE = re.compile(
    r"(?<![\w$.])data-main\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
_STIMULUS_FILE_VALUE_RE = re.compile(
    r"(?<![\w$.])data-[\w-]+-(?:src|image|file|href|poster|icon"
    r"|video|audio|download)-value\s*=\s*" + _ATTR_VALUE,
    re.IGNORECASE)
_SSI_INCLUDE_RE = re.compile(
    r"<!--\s*#include\s+(?:file|virtual)\s*=\s*"
    r"(?:\"([^\"]+)\"|'([^']+)')", re.IGNORECASE)
# JS 配置赋值形：worker/wasm 入口写在配置属性里不是 src/href，
# 赋值与对象字面两形同判；Monaco getWorkerUrl 返回字面即
# worker 文件。遗留安装/导航与 Turbo/htmx 等本地目标同
# window.open 口径（绝对后端路由由 _local_target 跳过）。
_CONFIG_ASSIGN_RE = re.compile(
    r"(?:\.\s*(?:workerSrc|wasmBinaryFile|mainScriptUrlOrBlob)"
    r"|\[\s*[\"'](?:workerSrc|wasmBinaryFile"
    r"|mainScriptUrlOrBlob)[\"']\s*\])"
    r"\s*(?:\|\||&&|\?\?)?=(?!=)\s*" + _LITERAL)
_CONFIG_PROP_RE = re.compile(
    r"\b(?:workerSrc|wasmBinaryFile|mainScriptUrlOrBlob)"
    r"\s*:\s*" + _LITERAL)
_GET_WORKER_URL_RE = re.compile(
    r"\bgetWorkerUrl\s*:\s*(?:function\s*\([^)]*\)\s*"
    r"\{\s*return\s+|\([^)]*\)\s*=>\s*|\w+\s*=>\s*)" + _LITERAL)
_LEGACY_NAV_RE = re.compile(
    r"(?:\bAddSearchProvider|\bmozApps\s*\.\s*install"
    r"|\bchrome\s*\.\s*webstore\s*\.\s*install"
    r"|\bdocument\s*\.\s*loadOverlay"
    r"|\bwindow\s*\.\s*openDialog|(?<![\w$.])openDialog"
    r"|\bTurbo\s*\.\s*visit|\bInAppBrowser\s*\.\s*open"
    r"|\.\s*openExternal|\bshowModalDialog)"
    r"\s*\(\s*" + _LITERAL)
_LEGACY_NAV_SECOND_RE = re.compile(
    r"(?:\bregisterContentHandler|\.\s*addPanel)"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_ADD_SEARCH_ENGINE_RE = re.compile(
    r"\.\s*addSearchEngine\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_HTMX_AJAX_RE = re.compile(
    r"\bhtmx\s*\.\s*ajax\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_INSTALL_TRIGGER_RE = re.compile(
    r"\bInstallTrigger\s*\.\s*install\s*\(\s*"
    r"\{([^;]{0,400}?)\}\s*\)")
# fix43 按名文件加载器（ML/播放器/地图层/Babylon/通知/
# 内容索引/jQuery 片段/Papa 下载形）。目录形加载器
# （faceapi loadFromUri、FilesetResolver wasm 目录、
# setDecoderPath 等）与 baseUrl 同口径不判定：脚本引用
# 按文件判定，目录存在也会误报。
_NAMED_FILE_LOAD_RE = re.compile(
    r"(?:\.\s*getBinaryContent|\bnsfwjs\s*\.\s*load"
    r"|\bSC\s*\.\s*Widget\s*\([^)]*\)\s*\.\s*load)"
    r"\s*\(\s*" + _LITERAL)
_TM_LOAD_RE = re.compile(
    r"\btm(?:Image|Pose|Audio)\s*\.\s*load\s*\(\s*"
    + _LITERAL + r"(?:\s*,\s*" + _LITERAL + r")?")
_BABYLON_ASSET_RE = re.compile(
    r"\bBABYLON\s*\.\s*(?:CubeTexture|HDRCubeTexture"
    r"|EquiRectangularCubeTexture|Texture|VideoTexture|Sound"
    r"|PhotoDome|VideoDome)\s*\(\s*(?:"
    + _LITERAL + r"\s*,\s*)?" + _LITERAL)
_PLAYER_CTOR_RE = re.compile(
    r"\b(?:flowplayer|new\s+(?:DPlayer|Artplayer|Plyr))"
    r"\s*\(")
_DECK_LAYER_RE = re.compile(r"\bnew\s+\w+Layer\s*\(")
_NOTIFICATION_CTOR_RE = re.compile(
    r"(?:new\s+Notification|\.\s*showNotification)\s*\(")
_CONTENT_INDEX_RE = re.compile(r"\.\s*index\s*\.\s*add\s*\(")
_JQUERY_LOAD_RE = re.compile(
    r"(?:\$|\bjQuery)\s*\([^;]{0,200}?\)\s*\.\s*load"
    r"\s*\(\s*" + _LITERAL)
_PAPA_PARSE_RE = re.compile(
    r"\bPapa\s*\.\s*parse\s*\(\s*" + _LITERAL)
_SPEECH_COMMANDS_RE = re.compile(
    r"\bspeechCommands\s*\.\s*create\s*\(")
# fix44 按名文件加载器续（Tesseract/ePub/Ruffle/p5/three
# loadAsync/Babylon 任务/Pixi Assets/CreateJS Sound/Spine/
# PlayCanvas/js-dos/CheerpJ/micropip/DuckDB/locateFile/
# Reveal/DotLottie/Webamp/Bitmovin/Amplitude）与自定义
# 元素文件属性（model-viewer 环境/天空盒、spline-viewer
# url）。目录形（Tesseract langPath/corePath、MIDI
# soundfontUrl、transformers 模型名/目录、Godot
# executable 无扩展名基路径）与 baseUrl 同口径不判定。
_NAMED_LOAD44_RE = re.compile(
    r"(?:\bTesseract\s*\.\s*recognize"
    r"|(?<![\w$.])ePub|\.\s*loadFromUrl"
    r"|\bcheerpjRunJar|\.\s*registerSound)"
    r"\s*\(\s*" + _LITERAL)
_BOOK_RE = re.compile(r"\bnew\s+Book\s*\(\s*" + _LITERAL)
_RUFFLE_RE = re.compile(
    r"\.\s*load\s*\(\s*(?:\{[^;]{0,200}?\burl\s*:\s*)?"
    + _LITERAL)
_P5_LOAD_RE = re.compile(
    r"(?<![\w$.])load(?:Image|Sound|Font|JSON|Model|Table"
    r"|Strings|XML|Bytes|SpriteSheet|Animation)"
    r"\s*\(\s*" + _LITERAL
    # fix45: 双字面参是 kaboom 的 name+file 形，首字面是名字
    # 不是文件（p5 第二参是回调非字面），不收首字面。
    + r"(?!\s*,\s*['\"`])")
_P5_SHADER_RE = re.compile(
    r"(?<![\w$.])loadShader\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_LOADER_ASYNC_RE = re.compile(
    r"\b\w*[Ll]oader\s*(?:\([^)]*\))?\s*\.\s*loadAsync"
    r"\s*\(\s*" + _LITERAL)
_BABYLON_TASK_RE = re.compile(
    r"\.\s*add(?:Texture|CubeTexture|HDRCubeTexture|Image"
    r"|BinaryFile)Task\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_BABYLON_MESH_TASK_RE = re.compile(
    r"\.\s*addMeshTask\s*\(\s*" + _LITERAL
    + r"\s*,\s*(?:\[[^\]]*\]|" + _LITERAL + r")"
    + r"\s*,\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_FILE_PROP44_RE = re.compile(
    r"\b(?:workerPath|coreURL|wasmURL|workerURL"
    r"|mainModule|mainWorker|pthreadWorker|skeleton|atlas)"
    r"\s*:\s*" + _LITERAL)
_LOCATE_FILE_RE = re.compile(
    r"\blocateFile\s*:\s*(?:function\s*\([^)]*\)"
    r"\s*\{\s*return\s+|\([^)]*\)\s*=>\s*|\w+\s*=>\s*)"
    + _LITERAL)
_MICROPIP_RE = re.compile(
    r"\bmicropip\s*\.\s*install\s*\(\s*" + _LITERAL)
_SEGMENT44_RE = re.compile(
    r"(?:\bAssets\s*\.\s*add\b|\.\s*registerSounds"
    r"|\bnew\s+(?:DotLottie|DotLottieWorker|Webamp|SpinePlayer)"
    r"|\bspine\s*\.\s*SpinePlayer"
    r"|\bReveal\s*\.\s*initialize"
    r"|\bAmplitude\s*\.\s*init)\s*\(")
_ASSETS_BUNDLE_RE = re.compile(
    r"\bAssets\s*\.\s*addBundle\s*\(\s*" + _LITERAL
    + r"\s*,\s*\{([^;]{0,600}?)\}\s*\)")
_CHEERPJ_MAIN_RE = re.compile(r"\bcheerpjRunMain\s*\(")
_JS_DOS_RE = re.compile(
    r"\bDos\s*\([^)]*\)\s*\.\s*run\s*\(\s*" + _LITERAL)
_BITMOVIN_RE = re.compile(
    r"\.\s*load\s*\(\s*\{\s*source\s*:\s*\{")
_CUSTOM_EL_RE = re.compile(
    r"(?<![\w$.])(?:environment-image|skybox-image)"
    r"\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
_SPLINE_VIEWER_RE = re.compile(
    r"<spline-viewer\b[^>]*?(?<![\w$.])url\s*=\s*"
    + _ATTR_VALUE, re.IGNORECASE)
# fix45 按名文件加载器续二（wavesurfer/fabric/Konva/Pixi
# Texture.from/d3 数据加载/onnx 已覆盖外：Vosk/ZXing/TUI/
# Snap/Jimp/cocos/Laya/RES/buzz/AV/Tone Buffer/MathJax/
# Impact/map loadImage/three Loader.load/kaboom 双参/
# OpenSeadragon/Unity 配置/mindar/arjs 属性）。目录形
# （Godot executable、Unity streamingAssetsUrl）不判定；
# 通用 .load/.open 只在 Loader 变量与 .dzi 形下判定。
_NAMED_LOAD45_RE = re.compile(
    r"(?:\bwavesurfer\s*\.\s*load"
    r"|\bfabric\s*\.\s*(?:Image\s*\.\s*fromURL"
    r"|loadSVGFromURL)"
    r"|\bKonva\s*\.\s*Image\s*\.\s*fromURL"
    r"|\bPIXI\s*\.\s*(?:Texture|Sprite|BaseTexture)"
    r"\s*\.\s*from"
    r"|\bd3\s*\.\s*(?:json|csv|tsv|text|xml|html|image|svg)"
    r"|\bVosk\s*\.\s*createModel"
    r"|\.\s*decodeFromImageUrl|\.\s*loadImageFromURL"
    r"|\bSnap\s*\.\s*load|\bJimp\s*\.\s*read"
    r"|\.\s*loadBundle|\bLaya\s*\.\s*loader\s*\.\s*load"
    r"|\bRES\s*\.\s*loadConfig"
    r"|\bnew\s+buzz\s*\.\s*sound"
    r"|\bAV\s*\.\s*Player\s*\.\s*fromURL"
    r"|\bTone\s*\.\s*Buffer\s*\.\s*fromUrl"
    r"|\bMathJax\s*\.\s*loader\s*\.\s*load"
    r"|\bnew\s+ig\s*\.\s*Image"
    r"|\.\s*loadImage"
    r"|\b\w*[Ll]oader\s*(?:\([^)]*\))?\s*\.\s*load)"
    r"\s*\(\s*" + _LITERAL)
_KABOOM_RE = re.compile(
    r"(?<![\w$.])load(?:Sprite|Sound|Font|JSON)"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_FILE_PROP45_RE = re.compile(
    r"\b(?:frameworkUrl|codeUrl|mainPack|tileSources"
    r"|manifestId|imageTargetSrc|sourceUrl"
    r"|cameraParametersUrl)\s*:\s*" + _LITERAL)
_SEGMENT45_RE = re.compile(
    r"(?:\bsoundManager\s*\.\s*createSound"
    r"|\bme\s*\.\s*loader\s*\.\s*load"
    r"|\bnew\s+(?:Aliplayer|XGPlayer|Player)"
    r"|\.\s*addSource"
    r"|\bjwplayer\s*\([^)]*\)\s*\.\s*setup)\s*\(")
_OSD_TILES_RE = re.compile(
    r"\btileSources\s*:\s*\[([^\]]*)\]")
_OSD_OPEN_RE = re.compile(r"\.\s*open\s*\(\s*" + _LITERAL)
_SCENE_ATTR_RE = re.compile(
    r"\b(?:imageTargetSrc|sourceUrl|cameraParametersUrl)"
    r"\s*:\s*([^\s;\"']+)", re.IGNORECASE)
# fix46 按名文件加载器续三（文档/数据/ML：SheetJS 与
# ExcelJS readFile、danfo/arquero 读表、mammoth path、
# pdf.js getDocument、ml5 模型、MediaPipe modelAssetPath、
# TinyMCE/CKEditor 配置文件属性、ffmpeg corePath、peaks
# dataUri、hyparquet file、PGlite/sqlocal/AsyncDuckDB、
# pyodide loadPackage、FairyGUI UIPackage、Pizzicato/Wad、
# Excalibur ImageSource/Sound、kaboom 余 load* 双参）与
# 后缀门通用 .load/.open（splinecode/riv/lottie/glb/
# gltf/fbx/usdz/epub/pdf 形，spline Application.load 与
# foliate/viewer.open 同形）。目录/名字形（UIPackage 无
# .fui 基路径、ml5 模型名、loadPackage 包名、TinyMCE
# skin_url 目录）与 baseUrl 同口径不判定；fetch 相对
# 目标与后端 API 不可分不判定（fix33 口径延续）。
_NAMED_LOAD46_RE = re.compile(
    r"(?:\bXLSX\s*\.\s*readFile|\.\s*xlsx\s*\.\s*readFile"
    r"|\b(?:dfd|danfo)\s*\.\s*read(?:CSV|Excel|JSON)"
    r"|\b(?:arquero|aq)\s*\.\s*load(?:CSV|JSON|Arrow|Parquet)"
    r"|\.\s*readParquet|\.\s*tableFromIPC"
    r"|\bduckdb\s*\.\s*instantiate"
    r"|\bnew\s+Pizzicato\s*\.\s*Sound"
    r"|\bnew\s+ImageSource)"
    r"\s*\(\s*" + _LITERAL)
_KABOOM46_RE = re.compile(
    r"(?<![\w$.])load(?:BitmapFont|Aseprite|SpriteAtlas"
    r"|Pedit|Music|Bean)\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL
    + r"(?:\s*,\s*" + _LITERAL + r")?")
_FILE_PROP46_RE = re.compile(
    r"\b(?:modelUrl|modelAssetPath|wasmLoaderPath"
    r"|wasmBinaryPath|content_css|language_url|icons_url"
    r"|customConfig|contentsCss|corePath)\s*:\s*" + _LITERAL)
_SUFFIX_LOAD_RE = re.compile(
    r"\.\s*(?:load|open)\s*\(\s*" + _LITERAL)
_SEGMENT46_RE = re.compile(
    r"(?:\bmammoth\s*\.\s*(?:convertToHtml|extractRawText)"
    r"|\bnew\s+Wad|\bpeaks\s*\.\s*init"
    r"|\bparquetRead|\bgetDocument)\s*\(\s*\{")
_ASYNC_DUCK_RE = re.compile(
    r"\bnew\s+AsyncDuckDB\s*\(\s*[^,()]+,\s*" + _LITERAL)
_PGLITE_RE = re.compile(r"\bnew\s+PGlite\s*\(\s*" + _LITERAL)
_SQLocal_RE = re.compile(r"\bsqlocal\s*\(\s*" + _LITERAL)
_EXCAL_SOUND_RE = re.compile(
    r"\bnew\s+Sound\s*\(\s*" + _LITERAL)
_ML5_RE = re.compile(r"\bml5\s*\.\s*\w+\s*\(\s*" + _LITERAL)
_LOAD_PACKAGE_RE = re.compile(
    r"\bpyodide\s*\.\s*loadPackage\s*\(\s*" + _LITERAL)
_UIPACKAGE_RE = re.compile(
    r"\bUIPackage\s*\.\s*loadPackage\s*\(\s*" + _LITERAL)
_GET_DOC_RE = re.compile(r"\bgetDocument\s*\(\s*" + _LITERAL)
_WASM_PATHS_RE = re.compile(
    r"\bwasmPaths\s*[:=]\s*\{([^;]{0,400}?)\}")
# fix47 按名文件加载器续四（流媒体清单后缀、Leaflet
# omnivore/KML/GPX 地图数据、播放器 switchUrl/switchVideo、
# Phaser load.html/css/animation/sceneFile/scenePlugin、
# 地图 loadStyle/setStyle 的 JSON 形、globe.gl 纹理、
# Cesium model uri 后缀形、Rive src、Laya loader.create、
# Cocos assetManager.loadAny 后缀形、workbox 预缓存字符串
# 条目与 addToCacheList）。服务/目录/名字形（esri
# featureLayer 服务端点、setStyle 样式名、DRACO/KTX2
# 解码器目录、RES 资源键）与 baseUrl 同口径不判定；
# fetch 相对目标与后端 API 不可分不判定（fix33 延续）。
_NAMED_LOAD47_RE = re.compile(
    r"(?:\bomnivore\s*\.\s*(?:csv|kml|gpx|topojson|wkt"
    r"|geojson)"
    r"|\bnew\s+L\s*\.\s*(?:KML|GPX)"
    r"|\bL\s*\.\s*(?:KML|GPX)"
    r"|\.\s*switchUrl"
    r"|\.\s*globeImageUrl"
    r"|\bLaya\s*\.\s*loader\s*\.\s*create)"
    r"\s*\(\s*" + _LITERAL)
_SEGMENT47_RE = re.compile(
    r"(?:\.\s*switchVideo|\bnew\s+Rive|\brive\s*\.\s*Rive)"
    r"\s*\(\s*\{")
_MAP_STYLE_RE = re.compile(
    r"\.\s*(?:loadStyle|setStyle)\s*\(\s*" + _LITERAL)
_URI_SUFFIX_RE = re.compile(r"\buri\s*:\s*" + _LITERAL)
_LOAD_ANY_RE = re.compile(r"\.\s*loadAny\s*\(\s*" + _LITERAL)
# fix48 按名文件加载器续五（TFLite 模型、dash.js
# attachSource 清单、shp 形状包、Observable
# FileAttachment、MiniSearch 索引、Tone Midi fromUrl、
# 地图 addImage 第二参、播放器 src 媒体后缀形、ffmpeg
# classWorkerURL、Highcharts plotBackgroundImage、
# DataTables ajax 字符串/Tabulator ajaxURL、Bloodhound
# prefetch 字符串、Plotly images source、ECharts graphic
# style image、PhotoSwipe dataSource/Fancybox show 的
# src、Cesium billboard image、Quagga inputStream src、
# 乐谱/模型后缀通用 load/open）。通用 .import 与
# SignaturePad fromDataURL 的 data-url 形、transformers
# 模型名不判定；fetch 相对目标与后端 API 不可分不判定
# （fix33 延续）。
_NAMED_LOAD48_RE = re.compile(
    r"(?:\bloadTFLiteModel|\.\s*attachSource|\bshp"
    r"|\bFileAttachment|\bMiniSearch\s*\.\s*loadJSON"
    r"|\.\s*fromUrl)"
    r"\s*\(\s*" + _LITERAL)
_ADD_IMAGE_RE = re.compile(
    r"\.\s*addImage\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_SRC_CALL_RE = re.compile(r"\.\s*src\s*\(\s*" + _LITERAL)
_FILE_PROP48_RE = re.compile(
    r"\b(?:classWorkerURL|plotBackgroundImage|ajaxURL"
    r"|ajax|prefetch)\s*:\s*" + _LITERAL)
_SEGMENT48_RE = re.compile(
    r"(?:\bimages\s*:\s*\[|\bstyle\s*:\s*\{"
    r"|\bdataSource\s*:\s*\[|\bFancybox\s*\.\s*show"
    r"\s*\(\s*\[|\bbillboard\s*:\s*\{"
    r"|\binputStream\s*:\s*\{)")
# fix49 按名文件加载器续六（GaussianSplats3D
# addSplatScene、Potree loadPointCloud、3d-tiles-renderer
# TilesRenderer 构造、Redoc.init 规格、am5.net.load、
# AnyChart loadJsonFile/loadXmlFile/fromJsonFile/
# fromXmlFile、sigma parsers.gexf/json、dhtmlx
# scheduler/gantt.load、FusionCharts dataSource 字符串、
# FullCalendar events 字符串、TcPlayer m3u8/flv 与
# ckplayer video、alphaTab file、WebFont custom urls
# 数组、通用 load/open 数组形与办公文档后缀、EmulatorJS
# EJS_gameUrl/EJS_biosUrl 赋值、rapi-doc spec-url 与
# elements-api apiDescriptionUrl 属性）。通用 .load 的
# 裸 .json 后缀不判定（与后端 API 不可分，fix33 延续，
# 只认按名加载器）；EJS_pathtodata 目录形不判定。
_NAMED_LOAD49_RE = re.compile(
    r"(?:\.\s*addSplatScene|\.\s*loadPointCloud"
    r"|\bnew\s+TilesRenderer|\bRedoc\s*\.\s*init"
    r"|\bnet\s*\.\s*load"
    r"|\.\s*(?:loadJsonFile|loadXmlFile|fromJsonFile"
    r"|fromXmlFile)"
    r"|\bparsers\s*\.\s*(?:gexf|json)"
    r"|\b(?:scheduler|gantt)\s*\.\s*load)"
    r"\s*\(\s*" + _LITERAL)
_FILE_PROP49_RE = re.compile(
    r"\b(?:dataSource|events|m3u8|flv|video|file)"
    r"\s*:\s*" + _LITERAL)
_URLS_ARRAY_RE = re.compile(r"\burls\s*:\s*\[([^\]]*)\]")
_LOAD_ARRAY_RE = re.compile(
    r"\.\s*(?:load|open)\s*\(\s*\[([^\]]*)\]")
_EJS_ASSIGN_RE = re.compile(
    r"\bEJS_(?:gameUrl|biosUrl)\s*=\s*" + _LITERAL)
_SPEC_ATTR_RE = re.compile(
    r"(?<![\w$.])(?:spec-url|apiDescriptionUrl)"
    r"\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
# fix50 按名文件加载器续七（SwaggerUI/Scalar/RedocStandalone
# 规格、OpenLayers 裸构造 VectorSource/ImageStatic/KML/
# GPX/TopoJSON 的 url、Phaser load.audioSprite/obj/mtl/
# font/tilemapImpact/unityAtlas 与 atlas/bitmapFont/
# aseprite 第二文件、RES.getResByUrl、Live2DModel.from/
# fromSync、mxUtils.load、shapefile.open/openDbf/openShp、
# parseGeoraster、DuckDB registerFileURL 第二参、zingchart
# dataurl、amCharts dataSource.url 赋值/配置、csv fromFile、
# arquero fromCSV/fromJSON、Tabulator setData 文件形、
# Perspective table 数据形、Nostalgist 核心/rom、epub.js
# epub()、inkjs Story/Compiler、DragonBones/Spine 数据、
# 通用 .load/.open 后缀扩图片/音频/模型/字体/数据/游戏
# 形）。WMS 服务端点、XYZ 瓦片模板、RES 资源键、通用
# .load 裸 .json 后缀不判定（fix33 延续）；fetch 相对
# 目标与后端 API 不可分不判定。
_NAMED_LOAD50_RE = re.compile(
    r"(?:\bRES\s*\.\s*getResByUrl"
    r"|\bLive2DModel\s*\.\s*from(?:Sync)?"
    r"|\bmxUtils\s*\.\s*load"
    r"|\bshapefile\s*\.\s*open(?:Dbf|Shp)?"
    r"|\bparseGeoraster"
    r"|\bRedocStandalone\s*\.\s*init"
    r"|\.\s*fromFile"
    r"|\b(?:arquero|aq)\s*\.\s*from(?:CSV|JSON|Arrow"
    r"|Parquet)"
    r"|\.\s*loadRom"
    r"|\bNostalgist\s*\.\s*(?:nes|snes|gb|gba|genesis"
    r"|n64|psx)"
    r"|(?<![\w$.])epub"
    r"|\binkjs\s*\.\s*(?:Story|Compiler)"
    r"|\.\s*loadDragonBonesData"
    r"|\.\s*readSkeletonData"
    r"|\bL\s*\.\s*(?:GeoJSON\s*\.\s*AJAX|shapefile)"
    r"|(?<![\w$.])fromUrl"
    r"|\bread_(?:csv|parquet|json_auto|file))"
    r"\s*\(\s*" + _LITERAL)
_SEGMENT50_RE = re.compile(
    r"(?:\b(?:SwaggerUIBundle|SwaggerEditorBundle)"
    r"|\bScalar\s*\.\s*createApiReference"
    r"|\bnew\s+(?:VectorSource|ImageStatic|KML|GPX"
    r"|TopoJSON|VectorTile)"
    r"|\bNostalgist\s*\.\s*launch"
    r"|\bam4core\s*\.\s*createFromConfig)"
    r"\s*\(\s*(?:[^;]{0,200}?\{)?")
_FILE_PROP50_RE = re.compile(
    r"\b(?:dataurl|dataUrl)\s*:\s*" + _LITERAL)
_DATASOURCE_URL_ASSIGN_RE = re.compile(
    r"\.\s*dataSource\s*\.\s*url\s*=\s*" + _LITERAL)
_REGISTER_FILE_URL_RE = re.compile(
    r"\.\s*registerFileURL\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_PHASER50_RE = re.compile(
    r"\.\s*load\s*\.\s*(?:audioSprite|obj|mtl|font"
    r"|tilemapImpact|unityAtlas)\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_PHASER_PAIR50_RE = re.compile(
    r"\.\s*load\s*\.\s*(?:atlas|atlasXML|bitmapFont"
    r"|aseprite|unityAtlas)\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_SET_DATA50_RE = re.compile(
    r"\.\s*setData\s*\(\s*" + _LITERAL)
_HOWL_ARRAY50_RE = re.compile(
    r"\bHowl\s*\(\s*\{[^;]{0,300}?"
    r"\bsrc\s*:\s*\[([^\]]*)\]")
_TABLE50_RE = re.compile(
    r"\b(?:perspective(?:\s*\.\s*worker\s*\(\s*\))?"
    r"|worker\s*\(\s*\))\s*\.\s*table\s*\(\s*"
    + _LITERAL)
# fix51 按名文件加载器续八（Cocos loadRemote、Google Maps
# loadGeoJson 与 HERE geojson Reader、ArcGIS GeoJSON/CSV/KML
# Layer url、Highcharts csvURL、globe.gl bump/background
# 纹理调用与属性、Ace setModuleUrl 第二参、PlayCanvas
# pc.Asset url 与 loadFromUrlAndFilename、FullCalendar
# eventSources url、jspreadsheet csv 与 Luckysheet loadUrl、
# PSPDFKit document/Apryse initialDoc/ONLYOFFICE document
# url、Redoc specUrl/rapi-doc loadSpec/Stoplight
# apiDescriptionUrl 属性形、Babylon GUI Image 第二参、
# Laya Scene.load、Vosk Model、Emscripten
# FS_createPreloadedFile 第三参、WebLLM model_lib、
# RPG Maker loadDataFile 第二参、CreateJS SpriteSheet
# images 数组、Plyr source 赋值、DragonBones
# loadTextureAtlasData、Shiki loadTheme/loadLanguage 文件形、
# MathJax loader 配置 load 数组文件形、DuckDB ATTACH、
# Perspective worker().table）。服务/名字/目录/模板形
# （FeatureLayer 服务端点、sprite 基路径、glyphs 模板、
# 主题/组件名、csv 文本）不判定；fetch 相对目标与后端
# API 不可分不判定（fix33 延续）。
_NAMED_LOAD51_RE = re.compile(
    r"(?:\.\s*loadRemote|\.\s*loadFromUrlAndFilename"
    r"|\.\s*(?:bumpImageUrl|backgroundImageUrl))"
    r"\s*\(\s*" + _LITERAL)
_GEOJSON51_RE = re.compile(
    r"(?:\.\s*loadGeoJson"
    r"|\bnew\s+H\s*\.\s*map\s*\.\s*geojson"
    r"\s*\.\s*Reader)\s*\(\s*" + _LITERAL)
_SPEC51_RE = re.compile(
    r"\.\s*loadSpec\s*\(\s*" + _LITERAL)
_LAYA_SCENE51_RE = re.compile(
    r"\bLaya\s*\.\s*Scene\s*\.\s*load\s*\(\s*"
    + _LITERAL)
_VOSK51_RE = re.compile(
    r"\bnew\s+Vosk\s*\.\s*Model\s*\(\s*" + _LITERAL)
_SHIKI51_RE = re.compile(
    r"\.\s*load(?:Theme|Language)\s*\(\s*" + _LITERAL)
_FILE_PROP51_RE = re.compile(
    r"\b(?:csvURL|bumpImageUrl|backgroundImageUrl"
    r"|initialDoc|specUrl|apiDescriptionUrl|model_lib)"
    r"\s*:\s*" + _LITERAL)
_GATED_PROP51_RE = re.compile(
    r"\b(?:csv|loadUrl)\s*:\s*" + _LITERAL)
_SEGMENT51_RE = re.compile(
    r"(?:\bnew\s+(?:GeoJSONLayer|CSVLayer|KMLLayer)"
    r"|\bnew\s+pc\s*\.\s*Asset"
    r"|\bPSPDFKit\s*\.\s*load"
    r"|\bDocsAPI\s*\.\s*DocEditor"
    r"|\beventSources?\s*:\s*\["
    r"|\.\s*source\s*=\s*\{)\s*\(?\s*\{?")
_ACE51_RE = re.compile(
    r"\bace\s*\.\s*config\s*\.\s*setModuleUrl"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_BABYLON_GUI51_RE = re.compile(
    r"\bnew\s+BABYLON\s*\.\s*GUI\s*\.\s*Image"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_RPG51_RE = re.compile(
    r"\.\s*loadDataFile\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_FS_PRELOAD51_RE = re.compile(
    r"\bFS_createPreloadedFile\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_DRAGON_ATLAS51_RE = re.compile(
    r"\.\s*loadTextureAtlasData\s*\(\s*" + _LITERAL
    + r"(?:\s*,\s*" + _LITERAL + r")?")
_SPRITESHEET51_RE = re.compile(
    r"\bnew\s+createjs\s*\.\s*SpriteSheet\s*\(\s*\{"
    r"[^;]{0,400}?\bimages\s*:\s*\[([^\]]*)\]")
_MATHJAX51_RE = re.compile(
    r"\bloader\s*:\s*\{[^;]{0,300}?\bload\s*:\s*"
    r"\[([^\]]*)\]")
_ATTACH51_RE = re.compile(
    r"\bATTACH\s+" + _LITERAL, re.IGNORECASE)
# fix52 按名文件加载器续九（Google KmlLayer 与 ArcGIS
# PictureMarkerSymbol url、xeokit loadXKT/loadIFC/loadGLTF/
# loadLAS src、AntV ImageLayer/RasterLayer source、MapLibre
# addSource video urls 数组、deck.gl GeoJson/Bitmap/
# Scenegraph/Terrain Layer 数据与纹理、WebTorrent add
# .torrent 文件形、LazyLoad.js/css、Laya3D Sprite3D/Mesh/
# Shader3D/Material/AnimationClip/Avatar load、Babylon
# addTextFileTask/addSoundTask 与 Phaser load.shader 双参、
# kaboom 前缀 load* 双参/三参、CreateJS loadManifest 与
# Bitmap、buzz.sound/Tone.Player/Tone.Sampler、dash.js
# initialize 清单第二参、bitmovin/Clappr/Vimeo/APlayer/
# DPlayer/Artplayer/xgplayer/Aliplayer 配置形、verovio
# loadData 与 JZZ MIDI SMF 文件形）。瓦片模板、magnet、
# soundfont 目录、资源名/服务形不判定；fetch 相对目标与
# 后端 API 不可分不判定（fix33 延续）。
_SEGMENT52_RE = re.compile(
    r"(?:\bnew\s+(?:google\s*\.\s*maps\s*\.\s*KmlLayer"
    r"|PictureMarkerSymbol|ImageLayer|RasterLayer"
    r"|deck\s*\.\s*GeoJsonLayer|BitmapLayer"
    r"|ScenegraphLayer|TerrainLayer|Clappr\s*\.\s*Player"
    r"|Vimeo\s*\.\s*Player|APlayer|DPlayer|Artplayer"
    r"|xgplayer\s*\.\s*Player|Aliplayer)"
    r"|\b(?:clappr|xgplayer)\s*\.\s*Player"
    r"|\bbitmovin(?:\s*\.\s*player)?\s*\.\s*Player"
    r"\s*\.\s*load"
    r"|\.\s*load(?:XKT|IFC|GLTF|LAS)"
    r"|\.\s*loadManifest\s*\(\s*\[)\s*\(?\s*\{?")
_VIDEO_URLS52_RE = re.compile(
    r"\.\s*addSource\s*\([^;]{0,400}?\burls\s*:\s*"
    r"\[([^\]]*)\]")
_LAZYLOAD52_RE = re.compile(
    r"\bLazyLoad\s*\.\s*(?:js|css)\s*\(\s*" + _LITERAL)
_LAYA3D52_RE = re.compile(
    r"\b(?:Laya\s*\.\s*)?(?:Sprite3D|Mesh|Shader3D"
    r"|Material|AnimationClip|Avatar)\s*\.\s*load\s*\(\s*"
    + _LITERAL)
_TORRENT52_RE = re.compile(
    r"\.\s*add\s*\(\s*" + _LITERAL)
_MANIFEST52_RE = re.compile(
    r"\.\s*loadManifest\s*\(\s*" + _LITERAL)
_BITMAP52_RE = re.compile(
    r"\bnew\s+createjs\s*\.\s*Bitmap\s*\(\s*" + _LITERAL)
_BUZZ_TONE52_RE = re.compile(
    r"(?:\bbuzz\s*\.\s*sound|\bTone\s*\.\s*Player)"
    r"\s*\(\s*" + _LITERAL)
_SAMPLER52_RE = re.compile(
    r"\bTone\s*\.\s*Sampler\s*\(")
_PAIR52_RE = re.compile(
    r"(?:\.\s*add(?:TextFile|Sound)Task"
    r"|\.\s*load\s*\.\s*shader"
    r"|\bkaboom\s*\.\s*load(?:Sprite|Sound|Font|JSON"
    r"|BitmapFont|Music|Bean|Pedit))\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_PAIR2_52_RE = re.compile(
    r"\bkaboom\s*\.\s*load(?:Aseprite|SpriteAtlas|Shader)"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_DASH_INIT52_RE = re.compile(
    r"\.\s*initialize\s*\([^,;]+,\s*" + _LITERAL)
_SCORE52_RE = re.compile(
    r"(?:\.\s*loadData|\bJZZ\s*\.\s*MIDI\s*\.\s*SMF)"
    r"\s*\(\s*" + _LITERAL)
# fix53 按名文件加载器续十（Babylon
# addEquiRectangularCubeTextureTask 双参、Tools.LoadFile/
# LoadImage 与 Async 形、CubeTexture.CreateFromPrefilteredData、
# SceneLoader.LoadAssetContainer/ImportAnimations 根+文件形、
# Excalibur ex.ImageSource/ex.Sound 前缀形、AntV L7 图层
# .source 文件形、OpenLayers GeoTIFF sources/overviews url、
# CreateJS loadFiles 数组 src、MediaElementPlayer/OGVPlayer
# src/poster 配置、gifler/APNG.parseURL、peaks setSource
# mediaUrl、Highcharts.getJSON、p5 loadTable 首参文件、
# vegaEmbed 规格 data.url）。服务 url、目录形、通用 .source、
# 瓦片模板、blob/对象形不判定；fetch 相对目标与后端 API
# 不可分不判定（fix33 延续）。
_SEGMENT53_RE = re.compile(
    r"(?:\bnew\s+(?:MediaElementPlayer|OGVPlayer|GeoTIFF)"
    r"|\bvegaEmbed|\.\s*setSource)\s*\(?\s*\{?")
_PAIR53_RE = re.compile(
    r"\.\s*addEquiRectangularCubeTextureTask\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_ROOTFILE53_RE = re.compile(
    r"\bSceneLoader\s*\.\s*(?:LoadAssetContainer"
    r"|ImportAnimations)(?:Async)?\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_NAMED53_RE = re.compile(
    r"(?:\bTools\s*\.\s*Load(?:File|Image)(?:Async)?"
    r"|\bCubeTexture\s*\.\s*CreateFromPrefilteredData"
    r"|\bex\s*\.\s*(?:ImageSource|Sound)"
    r"|\bgifler|\bAPNG\s*\.\s*parseURL"
    r"|\bHighcharts\s*\.\s*getJSON"
    r"|(?<![\w$.])loadTable)\s*\(\s*" + _LITERAL)
_L7_SOURCE53_RE = re.compile(
    r"\bnew\s+(?:PointLayer|LineLayer|PolygonLayer"
    r"|HeatmapLayer|RasterLayer|ImageLayer|WindLayer"
    r"|CityBuildingLayer|EarthLayer|MaskLayer|TileLayer)"
    r"\b[^;]{0,300}?\.\s*source\s*\(\s*" + _LITERAL)
_LOADFILES53_RE = re.compile(
    r"\.\s*loadFiles\s*\(\s*\[([^\]]*)\]")
# fix54 按名文件加载器续十一（Cesium 裸 DataSource.load
# 与 Model.fromGltf url、Phaser multiatlas 第二文件与
# spine/dragonbone 插件加载、Paper.js Raster/importSVG、
# Raphael/Two/SVG.js image、lightGallery dynamicEl 与
# GLightbox elements、zip.js HttpReader、MIDIjs.play、
# A-Frame gltf-model/obj-model/material 的 url() 形、
# citation/eprints/bepress/prism 学术 meta url 与
# yandex-tableau-widget logo）。abcjs 乐谱串、sigma/
# graphology 对象形、soundfont 乐器名、ion.sound 目录形、
# BlobReader 对象形不判定；fetch 相对目标与后端 API
# 不可分不判定（fix33 延续）。
_NAMED54_RE = re.compile(
    r"(?:\b(?:CzmlDataSource|GeoJsonDataSource"
    r"|KmlDataSource|GpxDataSource)\s*\.\s*load"
    r"|\.\s*importSVG|\bMIDIjs\s*\.\s*play"
    r"|\bHttpReader|\bnew\s+Two\s*\.\s*Texture"
    r"|\bnew\s+Raster)"
    r"\s*\(\s*" + _LITERAL)
_SEGMENT54_RE = re.compile(
    r"(?:\bModel\s*\.\s*fromGltf(?:Async)?"
    r"|\blightGallery|\bGLightbox"
    r"|\bnew\s+Raster)\s*\(\s*\{?")
_IMAGE54_RE = re.compile(
    r"(?:\bRaphael\s*\([^)]*\)|\bpaper|\bdraw)"
    r"\s*\.\s*image\s*\(\s*" + _LITERAL)
_PHASER_PAIR54_RE = re.compile(
    r"\.\s*load\s*\.\s*(?:multiatlas|spine)"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_PHASER_TRIPLE54_RE = re.compile(
    r"\.\s*load\s*\.\s*dragonbone\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_AFRAME54_RE = re.compile(
    r"(?<![\w$.])(?:gltf-model|obj-model|material)"
    r"\s*=\s*" + _ATTR_VALUE, re.IGNORECASE)
# fix55 按名文件加载器续十二（Spine AssetManager
# loadTexture/Text/Binary/Json、MMD loadWithAnimation
# 双参、RPG Maker ImageManager load* 与 loadBitmap
# 目录+文件、c3 data.url、Dygraph 文件第二参、OpenFL
# Assets.getBitmapData/Text/Sound/Bytes、videojs poster
# 配置、kaboom loadSpriteAtlas、melon loader.preload
# 数组 src、Impact ig.Image/ig.Sound、Quintus loadTMX、
# Kiwi loader addAudio/JSON/TextFile/BinaryFile/
# SpriteSheet/TextureAtlas 名+文件、Away3D
# AssetLibrary.load URLRequest、Flare loadFromFile、
# 地图标记图标（Google Marker/GroundOverlay、HERE
# H.map.Icon、Bing Pushpin、Yandex iconImageHref、
# AMap Marker/ImageLayer、Baidu BMap.Icon/GroundOverlay
# imageURL、Tencent MarkerStyle src、maptalks
# ImageLayer/markerFile）、Cesium BillboardGraphics
# image/ModelGraphics uri、deck.gl IconLayer
# iconMapping、AnyChart geoData 文件形）。Cesium
# terrain 目录/服务形、Paper importJSON 串形、SVG.js
# svg 串形、Egret 资源名形、deck 瓦片模板、ECharts
# 地图名形不判定；fetch 相对目标与后端 API 不可分
# 不判定（fix33 延续）。
_NAMED55_RE = re.compile(
    r"(?:\.\s*load(?:Texture|Text|Binary|Json|TextureAtlas)"
    r"|\bImageManager\s*\.\s*load(?:Animation|Battleback1"
    r"|Battleback2|Enemy|Character|Face|Parallax|Picture"
    r"|SvActor|SvEnemy|System|Tileset|Title1|Title2)"
    r"|\bAssets\s*\.\s*get(?:BitmapData|Text|Sound|Bytes)"
    r"|(?<![\w$.])loadSpriteAtlas"
    r"|\bQ\s*\.\s*loadTMX"
    r"|\bFlareActor\s*\.\s*loadFromFile"
    r"|\bH\s*\.\s*map\s*\.\s*Icon"
    r"|\bBMap\s*\.\s*Icon"
    r"|\bgoogle\s*\.\s*maps\s*\.\s*GroundOverlay"
    r"|\.\s*geoData)\s*\(\s*" + _LITERAL)
_PAIR55_RE = re.compile(
    r"(?:\.\s*loadWithAnimation"
    r"|\bImageManager\s*\.\s*loadBitmap"
    r"|\.\s*add(?:Audio|JSON|TextFile|BinaryFile"
    r"|SpriteSheet|TextureAtlas))\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_IMPACT55_RE = re.compile(
    r"\big\s*\.\s*(?:Image|Sound)\s*\(\s*" + _LITERAL)
_DYGRAPH55_RE = re.compile(
    r"\bDygraph\s*\(\s*[^,()]+,\s*" + _LITERAL)
_AWAY55_RE = re.compile(
    r"\bAssetLibrary\s*\.\s*load\s*\(\s*"
    r"(?:new\s+)?URLRequest\s*\(\s*" + _LITERAL)
_SEGMENT55_RE = re.compile(
    r"(?:\bc3\s*\.\s*generate|\bvideojs"
    r"|\.\s*preload\s*\(\s*\["
    r"|\bgoogle\s*\.\s*maps\s*\.\s*Marker"
    r"|\bMicrosoft\s*\.\s*Maps\s*\.\s*Pushpin"
    r"|\bymaps\s*\.\s*Placemark"
    r"|\bAMap\s*\.\s*(?:Marker|ImageLayer)"
    r"|\bBMap\s*\.\s*GroundOverlay"
    r"|\bTMap\s*\.\s*MarkerStyle"
    r"|\bmaptalks\s*\.\s*(?:ImageLayer|Marker)"
    r"|\bCesium\s*\.\s*(?:BillboardGraphics"
    r"|ModelGraphics)"
    r"|\bnew\s+IconLayer)\s*\(?\s*\{?")
# fix56 按名文件加载器续十三（Phaser load.audio/
# audioSprite 数组形、AnyChart loadCsvFile、Effekseer
# loadEffect、enchant preload 数组/单串、Speckle
# loadObject、TIC-80 loadCart、WasmBoy loadROM、
# DOSBox dosbox.run、Laya Scene.open、Impact ig.Font、
# Crafty sprite/audio.add、maptalks GeoJSONLayer data、
# krpano embedpano xml/swf、Pannellum/PhotoSphereViewer
# panorama/preview、OpenLayers ol.source.Vector url、
# GDevelop playSound/playMusic、Construct
# getProjectFileUrl）。名字形（无斜杠无扩展名）、
# maptalks/ol 内联对象形、Pannellum multiRes 目录形、
# krpano html5 模式串、DOSBox 第二参 exe 名不判定；
# fetch 相对目标与后端 API 不可分不判定（fix33 延续）。
_NAMED56_RE = re.compile(
    r"(?:\.\s*load(?:CsvFile|Effect|Object|Cart|ROM)"
    r"|\big\s*\.\s*Font"
    r"|\bCrafty\s*\.\s*sprite"
    r"|\bLaya\s*\.\s*Scene\s*\.\s*open"
    r"|\.\s*play(?:Sound|Music)"
    r"|\.\s*getProjectFileUrl"
    r"|\bdosbox\s*\.\s*run"
    r"|\.\s*preload)\s*\(\s*" + _LITERAL)
_ARRAY56_RE = re.compile(
    r"(?:\.\s*load\s*\.\s*(?:audio|audioSprite)"
    r"|\bCrafty\s*\.\s*audio\s*\.\s*add)"
    r"\s*\(\s*" + _LITERAL +
    r"(?:\s*,\s*" + _LITERAL + r")?\s*,\s*\[([^\]]*)\]")
_CRAFTY_AUDIO56_RE = re.compile(
    r"\bCrafty\s*\.\s*audio\s*\.\s*add\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_SEGMENT56_RE = re.compile(
    r"(?:\bembedpano"
    r"|\bpannellum\s*\.\s*viewer"
    r"|\bPhotoSphereViewer\s*\.\s*Viewer"
    r"|\bmaptalks\s*\.\s*GeoJSONLayer"
    r"|\bol\s*\.\s*source\s*\.\s*Vector)"
    r"\s*\(?\s*\{?")
# fix57 按名文件加载器续十四（Phaser load.video 数组/
# 配置形、CreateJS loadManifest 单对象 src、OpenFL
# Assets.loadBitmapData/Sound/Music/Bytes/Font 异步形、
# AssetLibrary.loadFromFile/Manifest、gbajs
# loadRomFromFile/loadSavedataFromFile、DOSBox
# dosboxUrl/wasmUrl 配置、Crafty.image、maptalks
# VectorLayer data、FairyGUI UIPackage.addPackage、
# Cocos assetManager.loadAny url 对象/loadRemote 数组、
# videojs src 数组形、jPlayer setMedia 媒体键、APlayer
# lrc、ArcGIS MediaLayer/VectorTileLayer style 文件形、
# deck.gl TextLayer fontUrl、pptxToHtml pptxFileUrl、
# PDFViewerApplication.open、xgplayer Player poster）。
# 名字形（无斜杠无扩展名）、ArcGIS 服务层 url、瓦片
# 模板、目录形不判定；fetch 相对目标与后端 API 不可
# 分不判定（fix33 延续）。
_NAMED57_RE = re.compile(
    r"(?:\bAssets\s*\.\s*load(?:BitmapData|Sound"
    r"|Music|Bytes|Font)"
    r"|\bAssetLibrary\s*\.\s*loadFrom(?:File|Manifest)"
    r"|\.\s*load(?:Rom|Savedata)FromFile"
    r"|\bCrafty\s*\.\s*image"
    r"|\bUIPackage\s*\.\s*addPackage"
    r"|\bPDFViewerApplication\s*\.\s*open)"
    r"\s*\(\s*" + _LITERAL)
_ARRAY57_RE = re.compile(
    r"(?:\.\s*load\s*\.\s*video"
    r"|\.\s*loadRemote)"
    r"\s*\(\s*(?:" + _LITERAL + r"\s*,\s*)?\[([^\]]*)\]")
_SEGMENT57_RE = re.compile(
    r"(?:\.\s*load\s*\.\s*video\s*\(\s*\{"
    r"|\.\s*loadManifest\s*\(\s*\{"
    r"|\bnew\s+Dosbox\s*\(\s*\{"
    r"|\bmaptalks\s*\.\s*VectorLayer"
    r"|\.\s*loadAny\s*\(\s*\{"
    r"|\.\s*jPlayer\s*\(\s*['\x22]setMedia['\x22]"
    r"|\bnew\s+APlayer"
    r"|\bnew\s+(?:MediaLayer|VectorTileLayer|TextLayer)"
    r"|\.\s*pptxToHtml"
    r"|\bPDFViewerApplication\s*\.\s*open\s*\(\s*\{"
    r"|\bnew\s+Player\s*\(\s*\{"
    r"|\.\s*src\s*\(\s*\[)")
# fix58 按名文件加载器续十五（Babylon HDRCubeTexture/
# EquiRectangularCubeTexture/SpriteManager/NodeMaterial
# ParseFromFileAsync、Pixi Assets.init manifest、Cesium
# SingleTileImageryProvider/MapboxStyleImageryProvider
# style 文件形/SkyBox sources、deck.gl SimpleMeshLayer
# mesh/texture、ECharts symbol image://、Highcharts
# backgroundImage/marker symbol url()、Chart.js
# choropleth outline、d3-graphviz dot、maplibre
# addSprite、Wad source、Amplitude songs、Plyr.setup
# poster、xgplayer/Clappr/Bitmovin/OGVPlayer 配置形、
# peaks.init mediaUrl、LABjs.script、Modernizr.load、
# Workbox 构造、registerSW url）。名字形、瓦片模板、
# 服务层 url、fetch 相对目标不判定（fix33 延续）。
_NAMED58_RE = re.compile(
    r"(?:\b(?:HDRCubeTexture|EquiRectangularCubeTexture)"
    r"\s*\(\s*(?:[\w$]+\s*,\s*)?"
    r"|\bLABjs\s*\.\s*script"
    r"|\bnew\s+Workbox"
    r"|\bgraphviz\s*\.\s*dot)\s*\(?\s*" + _LITERAL)
_SECOND58_RE = re.compile(
    r"(?:\bSpriteManager"
    r"|\bNode(?:Material|Geometry|Particle)"
    r"\s*\.\s*ParseFromFileAsync"
    r"|\.\s*addSprite)"
    r"\s*\(\s*" + _LITERAL + r"\s*,\s*" + _LITERAL)
_SYMBOL58_RE = re.compile(
    r"\bsymbol\s*[:=]\s*['\x22](?:image://|url\()"
    r"([^'\x22)]+)")
_SEGMENT58_RE = re.compile(
    r"(?:\bAssets\s*\.\s*init\s*\(\s*\{"
    r"|\bnew\s+(?:SingleTileImageryProvider"
    r"|MapboxStyleImageryProvider|SkyBox"
    r"|SimpleMeshLayer|Amplitude|OGVPlayer)\s*\(\s*\{"
    r"|\bHighcharts\s*\.\s*Chart\s*\("
    r"|\bnew\s+Chart\s*\("
    r"|\bWad\s*\(\s*\{"
    r"|\bPlyr\s*\.\s*setup\s*\("
    r"|\bxgplayer\s*\(\s*\{"
    r"|\bClappr\s*\.\s*Player\s*\(\s*\{"
    r"|\bBitmovin\s*\.\s*Player\s*\(\s*\{"
    r"|\bpeaks\s*\.\s*init\s*\(\s*\{"
    r"|\bModernizr\s*\.\s*load\s*\(\s*\{"
    r"|\bregisterSW\s*\(\s*\{)")
# fix59 按名文件加载器续十六（Pixi Assets.backgroundLoad/
# backgroundLoadBundle 单串与数组、yepnope 单串与数组、
# basket.require 小写全局 url 对象、steal 单串、maplibre
# setSprite 基路径、video.js poster 方法、SQLocal 构造与
# databasePath、MathJax.loader.load 赋值数组、Plotly
# react/newPlot image source、DotLottiePlayer src、
# model-viewer environmentImage/skyboxImage 属性赋值、
# Babylon CreateGroundFromHeightMap 第二参、Cesium
# billboard.image 赋值、DataTables ajax 对象 url、
# Bloodhound remote 对象 url、Impact ig.music.add、
# xeokit loadBCF）。名字形、瓦片/glyphs 模板、decoder/
# skin/theme/languages 目录形、fetch 相对目标不判定
# （fix33 延续）。
_NAMED59_RE = re.compile(
    r"(?:\bAssets\s*\.\s*backgroundLoad(?:Bundle)?"
    r"|\byepnope"
    r"|\bsteal"
    r"|\.\s*setSprite"
    r"|\.\s*poster"
    r"|\bnew\s+SQLocal"
    r"|\big\s*\.\s*music\s*\.\s*add"
    r"|\.\s*loadBCF)\s*\(\s*" + _LITERAL)
_ARRAY59_RE = re.compile(
    r"(?:\bAssets\s*\.\s*backgroundLoad(?:Bundle)?"
    r"|\byepnope)\s*\(\s*\[([^\]]*)\]"
    r"|\bMathJax\s*\.\s*loader\s*\.\s*load"
    r"\s*=\s*\[([^\]]*)\]")
_SECOND59_RE = re.compile(
    r"\bCreateGroundFromHeightMap\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_ASSIGN59_RE = re.compile(
    r"(?:\.(?:environmentImage|skyboxImage)"
    r"|\bbillboard\s*\.\s*image)\s*=\s*" + _LITERAL)
_SEGMENT59_RE = re.compile(
    r"(?:\bbasket\s*\.\s*require\s*\(\s*\{"
    r"|\bnew\s+(?:SQLocal|DotLottiePlayer)\s*\(\s*\{"
    r"|\bPlotly\s*\.\s*(?:react|newPlot)\s*\("
    r"|\.\s*DataTable\s*\(\s*\{"
    r"|\bnew\s+Bloodhound\s*\(\s*\{)")
# fix60 按名文件加载器续十七（HeadJS head.js 单串/数组/
# 多参、jsPDF addFont、Plotly topojsonURL 配置、Phaser
# load.scripts 单串与数组、Babylon GUI parseFromURLAsync、
# PlayCanvas loadScene、Yandex geoXml.load xml 形、PMTiles
# 构造、ECharts globe/map3D baseTexture/heightTexture、
# JW Player playlist 字符串、Cesium3DTileset url 对象、
# maptalks GLTFMarkerLayer symbol url、AlaSQL CSV/JSON/
# XLSX 字符串形、yepnope/Modernizr.load yep/nope/both、
# curl.js 数组、Ext.Loader.loadScript url 对象、YUI
# Y.Get.script/css、MooTools Asset.javascript/css/image、
# Polymer importHref）。名字形、snippet id、Ion assetId、
# decoder 目录形、fetch 相对目标不判定（fix33 延续）。
_NAMED60_RE = re.compile(
    r"(?:\.\s*addFont"
    r"|\.\s*parseFromURLAsync"
    r"|\.\s*loadScene"
    r"|\bgeoXml\s*\.\s*load"
    r"|\bnew\s+PMTiles"
    r"|\bY\s*\.\s*Get\s*\.\s*(?:script|css)"
    r"|\bAsset\s*\.\s*(?:javascript|css|image)"
    r"|\.\s*importHref)\s*\(\s*" + _LITERAL)
_HEADJS60_RE = re.compile(
    r"\bhead\s*\.\s*js\s*\(([^)]*)\)")
_ARRAY60_RE = re.compile(
    r"\.\s*load\s*\.\s*scripts\s*\(\s*"
    + _LITERAL + r"\s*,\s*\[([^\]]*)\]"
    r"|\bcurl\s*\(\s*\[([^\]]*)\]")
_SECOND60_RE = re.compile(
    r"\.\s*load\s*\.\s*scripts\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_ALASQL60_RE = re.compile(
    r"""\b(?:CSV|JSON|XLSX)\s*\(\s*\\?"([^"]+)"\s*\)"""
    r"""|\b(?:CSV|JSON|XLSX)\s*\(\s*\\?'([^']+)'\s*\)""")
_SEGMENT60_RE = re.compile(
    r"(?:\bExt\s*\.\s*Loader\s*\.\s*loadScript"
    r"\s*\(\s*\{"
    r"|\bCesium3DTileset\s*\(\s*\{"
    r"|\bGLTFMarkerLayer\s*\("
    r"|\bjwplayer\s*\([^)]*\)\s*\.\s*setup"
    r"\s*\(\s*\{"
    r"|\bPlotly\s*\.\s*(?:react|newPlot)\s*\("
    r"|\b(?:globe|map3D)\s*:\s*\{"
    r"|(?:\byepnope|\bModernizr\s*\.\s*load)"
    r"\s*\(\s*\{)")
_YEP_ARRAY60_RE = re.compile(
    r"\b(?:yep|nope|both)\s*:\s*\[([^\]]*)\]")
# fix61 按名文件加载器续十八（HeadJS head.load 多参只收
# 首参、Leaflet L.Icon 构造 iconUrl/shadowUrl（L.icon
# 已查）、TinyMCE theme_url 与 external_plugins 值、
# CKEditor plugins.addExternal 第二参、deck.gl 层配置
# deck. 前缀形与 iconMapping/image/mesh/texture/
# elevationData/scenegraph/fontAtlas 键、Highcharts
# chart backgroundImage 与 mapData、ECharts
# backgroundColor image 对象、FullCalendar
# addEventSource、CreateJS Bitmap/SpriteSheet 无 new
# 形、DPlayer/Artplayer/Aliplayer 无 new 配置形、
# Peaks 构造 mediaUrl）。名字形、瓦片模板、目录形
# （imagePath/skin_url/decoder）、fetch 相对目标不判定
# （fix33 延续）。
_NAMED61_RE = re.compile(
    r"(?:\.\s*addEventSource"
    r"|\bcreatejs\s*\.\s*Bitmap)\s*\(\s*" + _LITERAL)
_HEADLOAD61_RE = re.compile(
    r"\bhead\s*\.\s*load\s*\(([^)]*)\)")
_PAIR61_RE = re.compile(
    r"\.\s*addExternal\s*\(\s*" + _LITERAL
    + r"\s*,\s*" + _LITERAL)
_FILE_PROP61_RE = re.compile(
    r"\b(?:theme_url|iconUrl|shadowUrl|iconRetinaUrl"
    r"|backgroundImage|mapData)\s*:\s*" + _LITERAL)
_EXT_PLUGINS61_RE = re.compile(
    r"\bexternal_plugins\s*:\s*\{([^;]{0,400}?)\}")
_SPRITESHEET61_RE = re.compile(
    r"\bcreatejs\s*\.\s*SpriteSheet\s*\(\s*\{"
    r"[^;]{0,400}?\bimages\s*:\s*\[([^\]]*)\]")
_SEGMENT61_RE = re.compile(
    r"(?:\b(?:new\s+)?deck\s*\.\s*\w+Layer"
    r"|(?<![\w$.])(?:DPlayer|Artplayer|Aliplayer)"
    r"|\bnew\s+Peaks|\bbackgroundColor\s*:\s*\{)"
    r"\s*\(?\s*\{?")
# fix62 按名文件加载器续十九（FullCalendar eventSources
# 数组、dhtmlx vault.data.load、jqGrid/flexigrid/
# bootstrapTable url、Perspective worker.table、amCharts
# geodataSource.url 赋值、XlsxPopulate.fromFileAsync、
# PDFKit doc.font/image、PptxGenJS addImage/addMedia/
# background/bkgd path、Tone.Buffers 值、Cesium SkyBox
# sources 值、TinyMCE content_css 数组与 PluginManager.
# load 第二参、CKEditor contentsCss 数组、nicEditor
# iconsPath、elRTE cssfiles 数组、wysihtml5 stylesheets
# 数组、jHtmlArea css、KerasJS filepath）。名字形、目录
# 形、上传/API 端点、fetch 相对目标不判定（fix33 延续）。
_NAMED62_RE = re.compile(
    r"(?:\bvault\s*\.\s*data\s*\.\s*load"
    r"|\bXlsxPopulate\s*\.\s*fromFileAsync"
    r"|\bdoc\s*\.\s*(?:font|image)"
    r"|\bworker\s*\.\s*table)\s*\(\s*" + _LITERAL)
_PAIR62_RE = re.compile(
    r"\.\s*PluginManager\s*\.\s*load\s*\(\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_ARRAY_PROP62_RE = re.compile(
    r"\b(?:content_css|contentsCss|cssfiles|stylesheets"
    r"|eventSources)\s*:\s*\[([^\]]*)\]")
_FILE_PROP62_RE = re.compile(
    r"\b(?:iconsPath|filepath)\s*:\s*" + _LITERAL)
_ASSIGN62_RE = re.compile(
    r"\.\s*geodataSource\s*\.\s*url\s*=\s*"
    + _LITERAL)
_SEGMENT62_RE = re.compile(
    r"(?:\.\s*(?:addImage|addMedia|defineSlideMaster"
    r"|bootstrapTable|jqGrid|flexigrid|htmlarea)"
    r"|\.\s*background\s*=)\s*\(?\s*\{?")
_VALUES62_RE = re.compile(
    r"(?:\bnew\s+Tone\s*\.\s*Buffers"
    r"|\bSkyBox)\s*\(\s*\{")
# fix63 按名文件加载器续二十（THEOplayer 构造 sources、
# RadiantMP init src 的 hls/dash/mp4、SVGA Parser.load、
# PAGFile.load、Vap src/config、JSX 花括号属性字面量、
# AngularJS/Vue/Alpine/Angular 绑定属性字面量、
# React.createElement/h 媒体标签 props、Angular
# renderer.setAttribute 三参、Lit 属性绑定字面量）。
# 名字形、变量形、插值形、非媒体标签 props、fetch
# 相对目标不判定（fix33 延续）。
_NAMED63_RE = re.compile(
    r"(?:\bSVGA\s*\.\s*Parser\s*\(\s*\)"
    r"|\bPAGFile)\s*\.\s*load\s*\(\s*" + _LITERAL)
_SEGMENT63_RE = re.compile(
    r"(?:\bTHEOplayer\s*\.\s*Player|\bRadiantMP"
    r"|\bnew\s+Vap)\s*\(")
_ARRAY63_RE = re.compile(
    r"\b(?:hls|dash|mp4|src)\s*:\s*\[([^\]]*)\]")
_JSX_ATTR63_RE = re.compile(
    r"\b(?:src|href|poster|data|action|formAction)"
    r"\s*=\s*\{\s*" + _LITERAL + r"\s*\}")
_BIND_ATTR63_RE = re.compile(
    r"(?:\bng-(?:src|href)\s*=\s*"
    r"(?:\"([^\"]*)\"|'([^']*)')"
    r"|(?:(?<![\w$.-]):(?:src|href)"
    r"|\bx-bind:(?:src|href)|\[(?:src|href)\])"
    r"\s*=\s*(?:\"\s*'([^']*)'\s*\""
    r"|'\s*\"([^\"]*)\"\s*'))")
_CREATE63_RE = re.compile(
    r"(?:\bReact\s*\.\s*createElement"
    r"|(?<![\w$.])h)\s*\(\s*"
    r"(?:\"(?:img|video|audio|source|track|iframe"
    r"|embed|object|a|link|script|input|form)\""
    r"|'(?:img|video|audio|source|track|iframe"
    r"|embed|object|a|link|script|input|form)')"
    r"\s*,\s*\{")
_RENDERER63_RE = re.compile(
    r"\.\s*setAttribute\s*\(\s*[\w$.]+\s*,\s*"
    r"(?:\"(?:src|href|poster|data|action)\""
    r"|'(?:src|href|poster|data|action)')\s*,\s*"
    + _LITERAL)
_LIT_PROP63_RE = re.compile(
    r"\.(?:src|href|poster)\s*=\s*\$\{\s*"
    + _LITERAL + r"\s*\}")
# fix64 按名文件加载器续二十一（Lit 平属性绑定、RN
# source uri、JSX/框架组件与模板标记字符串属性、
# Tailwind/styled/Chakra CSS url、DOM 创建 props、
# Magnific/Colorbox/FilePond、Plupload/SWFUpload/
# Uploadify 遗留 SWF、Fluid/Bitmovin、Magenta/
# Soundfont/AsyncAPI/TUI/Shiki/Trumbowyg/Rive wasm/
# Apex/am5/Pintura/Babylon CubeFromImages/MathJax
# loader.load 赋值数组、createVNode/m 媒体 props、
# Angular renderer.setProperty）。名字形、变量形、
# 非媒体标签、上传/API 端点、fetch 相对目标不判定
# （fix33 延续）。
_LIT_ATTR64_RE = re.compile(
    r"(?<!\.)\b(?:src|href|poster)\s*=\s*\$\{\s*"
    + _LITERAL + r"\s*\}")
_RN_URI64_RE = re.compile(
    r"\bsource\s*(?::|=)\s*\{\{?\s*uri\s*:\s*"
    + _LITERAL)
_TAG64_RE = re.compile(
    r"<(?:img|video|audio|source|track|iframe|embed"
    r"|object|a|link|script|input|form|Image"
    r"|StaticImage|NuxtImg|CardMedia|Avatar|FastImage"
    r"|ImageBackground|v-img|v-avatar|el-image"
    r"|el-avatar|ion-img|q-img|turbo-frame"
    r"|model-viewer|spline-viewer|Box|Flex|Stack"
    r"|Grid|Container)\b[^>]*>")
_TAG_ATTR64_RE = re.compile(
    r"\b(?:src|href|poster|image|data|action"
    r"|formAction|lazy-src|data-lazy|data-src"
    r"|data-original|background|bgImage"
    r"|backgroundImage)\s*=\s*(?:\{\s*)?"
    + _LITERAL)
_TAILWIND64_RE = re.compile(
    r"bg-\[url\(\s*(?:'([^']*)'|\"([^\"]*)\""
    r"|([^'\")\]]+))")
_CSS64_RE = re.compile(r"\bcss\s*`([^`]*)`")
_URLFN64_RE = re.compile(
    r"url\(\s*(?:'([^']*)'|\"([^\"]*)\""
    r"|([^'\")\s]+))\s*\)")
_NAMED64_RE = re.compile(
    r"(?:\b(?:MusicVAE|MusicRNN)\s*\("
    r"|\bSoundfont\s*\.\s*instrument\s*\([^,()]+,"
    r"|\bloadWasm\s*\("
    r"|\bRuntimeLoader\s*\.\s*setWasmUrl\s*\()"
    r"\s*" + _LITERAL)
_SEGMENT64_RE = re.compile(
    r"(?:\$\s*\(\s*[\"']<(?:img|video|audio|iframe"
    r"|embed|object|a|link|script|input|form)\b"
    r"|\bnew\s+Element\s*\(\s*[\"'](?:img|video"
    r"|audio|iframe|embed|object|a|link|script|input"
    r"|form)[\"']"
    r"|\bBuilder\s*\.\s*node\s*\(\s*[\"'](?:img"
    r"|video|audio|iframe|embed|object|a|link|script"
    r"|input|form)[\"']"
    r"|\b(?:domConstruct|dojo)\s*\.\s*create\s*\("
    r"\s*[\"'](?:img|video|audio|iframe|embed|object"
    r"|a|link|script|input|form)[\"']"
    r"|\bExt\s*\.\s*create\s*\(\s*(?:[\"']Ext\.Img"
    r"[\"']|\{[^;]{0,80}?\bxtype\s*:\s*[\"']image"
    r"[\"'])"
    r"|\bcreateVNode\s*\([^;]{0,80}?[\"'](?:img"
    r"|video|audio|source|track|iframe|embed|object|a"
    r"|link|script|input|form)[\"']"
    r"|(?<![\w$.])m\s*\(\s*[\"'](?:img|video|audio"
    r"|source|track|iframe|embed|object|a|link|script"
    r"|input|form)[\"']\s*,\s*\{"
    r"|\bmagnificPopup\s*(?:\.\s*open\s*)?\("
    r"|\bcolorbox\s*\(\s*\{"
    r"|\bFilePond\s*\.\s*(?:create|setOptions)\s*\("
    r"|\bplupload\s*\.\s*Uploader\s*\(\s*\{"
    r"|\bpluploadQueue\s*\(\s*\{"
    r"|\bnew\s+SWFUpload\s*\(\s*\{"
    r"|\buploadify\s*\(\s*\{"
    r"|\bfluidPlayer\s*\("
    r"|\bAsyncApiStandalone\s*\.\s*render\s*\("
    r"|\bnew\s+(?:tui\s*\.\s*)?ImageEditor\s*\("
    r"|\btrumbowyg\s*\(\s*\{"
    r"|\bnew\s+ApexCharts\s*\("
    r"|\bPicture\s*\.\s*new\s*\("
    r"|\bappendEditor\s*\(\s*\{"
    r")")
_BITMOVIN64_RE = re.compile(r"\bbitmovin\b")
_LOAD64_RE = re.compile(r"\b\w+\s*\.\s*load\s*\(\s*\{")
_ARRAY64_RE = re.compile(
    r"(?:\bCreateFromImages\s*\(\s*\["
    r"|\bloader\s*\.\s*load\s*=\s*\[)([^\]]*)\]")
_SETPROP64_RE = re.compile(
    r"\.\s*setProperty\s*\(\s*[\w$.]+\s*,\s*"
    r"(?:\"(?:src|href|poster|data|action)\""
    r"|'(?:src|href|poster|data|action)')\s*,\s*"
    + _LITERAL)
# fix65 按名文件加载器续二十二（Paper Raster、Tone
# Convolver 字符串形、Babylon Tools.LoadScript 与
# Async 加载器、MMD loadAnimation、Electron loadURL、
# Cloudinary videoPlayer source、Pizzicato path、
# elevateZoom/Magnifier 缩放图、Matter sprite texture、
# Cesium ParticleSystem image、Peaks dataUri、Expo
# createAsync uri、Tauri WebviewWindow url、FusionCharts
# jsonurl data、Filerobot source、FontFace src 对象形、
# vis DataSet image、i18next loadPath 静态形、MapLibre
# sprite 基路径、Godot executable 路径、Cytoscape
# background-image、spline/rive/dotlottie/lottie player
# 标记、Sirv div data-src）。名字形、变量形、模板形、
# 内联数据对象、上传/API 端点、fetch 相对目标不判定
# （fix33 延续）。
_NAMED65_RE = re.compile(
    r"(?:\bnew\s+(?:paper\s*\.\s*)?Raster\s*\("
    r"|\bnew\s+Tone\s*\.\s*Convolver\s*\("
    r"|\bBABYLON\s*\.\s*(?:Tools\s*\.\s*LoadScript"
    r"|ImportMeshAsync|AppendAsync|LoadAsync"
    r"|LoadAssetContainerAsync|ImportAnimationsAsync)\s*\("
    r"|\bloadAnimation\s*\("
    r"|\.\s*loadURL\s*\("
    r"|\bvideoPlayer\s*\([^)]*\)\s*\.\s*source\s*\()"
    r"\s*" + _LITERAL)
_SEGMENT65_RE = re.compile(
    r"(?:\bRaster\s*\(\s*\{"
    r"|\bPizzicato\s*\.\s*Sound\s*\("
    r"|\belevateZoom\s*\(\s*\{"
    r"|\bmagnifier\s*\.\s*attach\s*\(\s*\{"
    r"|\bsprite\s*:\s*\{"
    r"|\bParticleSystem\s*\(\s*\{"
    r"|\bPeaks\s*\.\s*init\s*\(\s*\{"
    r"|\bcreateAsync\s*\(\s*\{"
    r"|\bWebviewWindow\s*\("
    r"|\bFusionCharts\s*\(\s*\{"
    r"|\bFilerobotImageEditor\s*\("
    r"|\bFontFace\s*\([^,()]+,\s*\{"
    r"|\bDataSet\s*\("
    r"|\bshape\s*:\s*[\"']image[\"'])")
_KEY65_RE = re.compile(
    r"(?:\b(?:loadPath|sprite|executable)\s*:\s*"
    r"|[\"']background-image[\"']\s*:\s*)" + _LITERAL)
_TAG65_RE = re.compile(
    r"(?:<(?:spline-viewer|rive-player|dotlottie-player"
    r"|lottie-player)\b[^>]*>"
    r"|<[^>]*\bSirv\b[^>]*>)")
_TAG_ATTR65_RE = re.compile(
    r"\b(?:src|url|data-src)\s*=\s*(?:\{\s*)?"
    + _LITERAL)
# fix66 按名文件加载器续二十三（Photo Sphere Viewer
# panorama、krpano loadpano、CesiumTerrainProvider url、
# Mol* loadStructureFromUrl/loadPdb/loadEmdb、IGV
# fastaURL/indexURL/track url、xeokit 插件 load src、
# IFC setWasmPath、Pyodide indexURL、Vosk createModel、
# MediaPipe FilesetResolver wasm 目录、JASSUB/
# SubtitlesOctopus subUrl/workerUrl/wasmUrl/fonts、v86
# bios/磁盘 url、transformers env.localModelPath/
# cacheDir、wasm-bindgen module_or_path、JBrowse
# *Location uri、GaussianSplats3D addSplatScenes path、
# Spark SplatMesh url、MIDI soundfontUrl、ion.sound
# path、MediaElement setSrc、Galleria.loadTheme、
# blueimp Gallery href、nanogallery2 src/srct、
# Highcharts pattern image、tesseract langPath、
# sherpa-onnx modelConfig 编解码器/tokens、Piper
# voice、DWV loadURLs、Viewer url、cropper.replace、
# video.js addRemoteTextTrack src、three decoder/
# transcoder 路径、NiiVue loadVolumes url、loadModel/
# loadDxf/loadIfc、cornerstone loadAndCacheImage、
# PIXI Sprite/Texture.from、CheerpX HttpDevice.create、
# joint xlink:href）。名字形（含斜杠的 Aladin survey
# ID、gradio space id、webllm model repo）、变量形、
# 目录形（faceapi loadFromUri）、上传/API 端点、fetch
# 相对目标不判定（fix33 延续）。
_NAMED66_RE = re.compile(
    r"(?:\.\s*(?:setPanorama|loadStructureFromUrl"
    r"|loadPdb|loadEmdb|setSrc|loadModel|loadDxf"
    r"|loadIfc|loadAndCacheImage)\s*\("
    r"|\bloadpano\s*\("
    r"|\b[Ss]etWasmPath\s*\("
    r"|\bcreateModel\s*\("
    r"|\bFilesetResolver\s*\.\s*for\w+Tasks\s*\("
    r"|\bGalleria\s*\.\s*loadTheme\s*\("
    r"|\b(?:Sprite|Texture|BaseTexture)\s*\.\s*from"
    r"\s*\("
    r"|\b(?:HttpDevice|CloudDevice)\s*\.\s*create"
    r"\s*\("
    r"|\bcropper\s*\.\s*replace\s*\("
    r"|\b(?:setDecoderPath|setTranscoderPath"
    r"|setBasisPath|setKTX2TranscoderPath)\s*\()"
    r"\s*" + _LITERAL)
_SEGMENT66_RE = re.compile(
    r"(?:\bnew\s+Viewer\s*\(\s*(?:[\w$.]+\s*,\s*)?\{"
    r"|\bCesiumTerrainProvider\s*\(\s*\{"
    r"|\bigv\s*\.\s*createBrowser\s*\("
    r"|\.\s*loadTrack\s*\(\s*\{"
    r"|\b(?:XKTLoaderPlugin|GLTFLoaderPlugin"
    r"|DotBIMLoaderPlugin|LASLoaderPlugin"
    r"|CityJSONLoaderPlugin)\b[^;]{0,80}?"
    r"\.\s*load\s*\(\s*\{"
    r"|\bloadPyodide\s*\(\s*\{"
    r"|\bnew\s+(?:JASSUB|SubtitlesOctopus)\s*\("
    r"\s*\{"
    r"|\bnew\s+V86\s*\(\s*\{"
    r"|\.\s*addSplatScenes\s*\(\s*\["
    r"|\bSplatMesh\s*\(\s*\{"
    r"|\bMIDI\s*\.\s*loadPlugin\s*\(\s*\{"
    r"|\bion\s*\.\s*sound\s*\(\s*\{"
    r"|\bblueimp\s*\.\s*Gallery\s*\(\s*\["
    r"|\.\s*nanogallery2\s*\(\s*\{"
    r"|\bpattern\s*:\s*\{"
    r"|\bcreateWorker\s*\("
    r"|\bmodelConfig\s*:\s*\{"
    r"|\b(?:PiperWeb|PiperTTS)\b"
    r"|\.\s*addRemoteTextTrack\s*\(\s*\{"
    r"|\.\s*(?:loadVolumes|loadMeshes)\s*\(\s*\["
    r"|\b\w+Location\s*:\s*\{)")
_KEY66_RE = re.compile(
    r"(?:\bmodule_or_path\s*:\s*"
    r"|\benv\s*\.\s*(?:localModelPath|cacheDir)"
    r"\s*=\s*"
    r"|\.\s*attr\s*\(\s*[\"'](?:image/)?xlink:href"
    r"[\"']\s*,\s*)" + _LITERAL)
_ARRAY66_RE = re.compile(
    r"\bloadURLs\s*\(\s*\[([^\]]*)\]")
# fix67 按名文件加载器续二十四（Angular
# templateUrl/styleUrl/styleUrls、Leaflet
# Icon.Default.imagePath、OpenLayers 裸 Icon src、
# MapLibre setRTLTextPlugin、loaders.gl
# load/loadInBatches/fetchFile、deck
# fillPatternAtlas/patternAtlas、AntV Source 首参/
# registerImage、Ace config.set *Path、Ext
# Loader.setPath/setConfig paths、js-dos Dos
# url/wdosboxUrl 与 emulators.dosbox*、Electron
# loadExtension、Spine loadSkeletonData/loadSkeleton、
# Live2D jsonPath/Live2DModel/CubismModel.fromSettings、
# Phaser/three setBaseURL/setPath/setResourcePath/
# setLibraryPath、SVG.js SVG().image/use 与 draw.use、
# pattern/marker.image、fabric Pattern source 与
# setBackgroundImage/setOverlayImage、backgroundImage
# 赋值、KnightLab TL.Timeline/StoryMap 二参、itowns
# Fetcher.* 与 OGC3DTilesLayer/Giro3D Tiles3D source
# url、GoJS Picture source、onnxruntime wasmPaths
# 字符串/对象形、Flutter canvasKitBaseUrl、Tauri
# convertFileSrc、Unity streamingAssetsUrl 全形）。
# 名字形、变量形、AMD 模块 specifier、目录形
# （faceapi loadFromUri）、上传/API 端点、fetch
# 相对目标不判定（fix33 延续）。
_NAMED67_RE = re.compile(
    r"(?:\bsetRTLTextPlugin\s*\("
    r"|\.\s*(?:loadExtension"
    r"|loadSkeletonData|loadSkeleton|setBaseURL|setPath"
    r"|setResourcePath|setLibraryPath|setBackgroundImage"
    r"|setOverlayImage|fromSettings)\s*\("
    r"|(?<![\w$.])(?:load|loadInBatches|fetchFile)"
    r"\s*\("
    r"|\bemulators\s*\.\s*(?:dosboxWorker"
    r"|dosboxDirect|dosboxNode)\s*\("
    r"|\bnew\s+(?:Source|Live2DModel)\s*\("
    r"|\bconvertFileSrc\s*\("
    r"|\b[Ll]ive2[Dd]Model\s*\.\s*from\s*\("
    r"|\bSVG\s*\(\s*\)\s*\.\s*(?:image|use)\s*\("
    r"|\bdraw\s*\.\s*use\s*\("
    r"|\b(?:pattern|marker)\s*\.\s*image\s*\("
    r"|\.\s*config\s*\.\s*set\s*\(\s*[\"']"
    r"[^\"']*Path[\"']\s*,\s*"
    r"|\bExt\s*\.\s*Loader\s*\.\s*setPath\s*\("
    r"\s*[^,()]+,\s*"
    r"|\.\s*registerImage\s*\(\s*[^,()]+,\s*"
    r"|\bTL\s*\.\s*(?:Timeline|StoryMap)\s*\("
    r"\s*[^,()]+,\s*"
    r"|\bFetcher\s*\.\s*\w+\s*\()"
    r"\s*" + _LITERAL)
_SEGMENT67_RE = re.compile(
    r"(?:\bnew\s+Icon\s*\(\s*\{"
    r"|\bfabric\s*\.\s*Pattern\s*\(\s*\{"
    r"|\bDos\s*\(\s*[^,()]+,\s*\{"
    r"|\b(?:OGC3DTilesLayer|Tiles3D)\s*\("
    r"|\bPicture\s*(?:\(\s*\{|,\s*\{)"
    r"|\bwasmPaths\s*=\s*\{)")
_KEY67_RE = re.compile(
    r"(?:\b(?:templateUrl|styleUrl|fillPatternAtlas"
    r"|patternAtlas|jsonPath|canvasKitBaseUrl"
    r"|streamingAssetsUrl)\s*:\s*"
    r"|\bL\s*\.\s*Icon\s*\.\s*Default\s*\."
    r"\s*imagePath\s*=\s*"
    r"|\bwasmPaths\s*=\s*"
    r"|\.\s*backgroundImage\s*=\s*)" + _LITERAL)
_ARRAY67_RE = re.compile(
    r"\bstyleUrls\s*:\s*\[([^\]]*)\]")
_PATHS67_RE = re.compile(
    r"\bExt\s*\.\s*Loader\s*\.\s*setConfig\s*\(")
# fix68 按名文件加载器续二十五（TomTom tt.Map style、
# Cesium Resource url/fetch* 与 buildModuleUrl、
# esriConfig.assetsPath、drei useGLTF/useTexture、
# twgl.createTextures、View360 panorama、Pannellum
# multiRes basePath/fallbackPath、Pano2VR
# readConfigUrl、SpriteSpin source 数组、CI360Viewer
# folder、Spotlight.show、Juxtapose JXSlider、
# Croppie bind、Kendo transport read、Syncfusion
# DataManager、jqx dataAdapter、Webix ui url、
# MooTools Asset.images、Prototype Ajax.Updater、
# jQuery Mobile loadPage/changePage、Onsen pushPage、
# quicklink urls、Framework7 views.create、Unpoly
# up.render、alphaTab loadSoundFont、geotiff
# fromUrls 双参、JointJS attr xlinkHref、Monogatari
# assetsPath root、Azure atlas.io.read、AmCharts
# dataLoader、FlowPaper PDFFile、flipBook/FlipBook/
# wowBook、ePub.Book、Podlove audio、Observable Plot
# image、Cesium ImageMaterialProperty/Material image）。
# 名字形、变量形、瓦片/路径模板（{z}/{x}/{y}、%N）、
# 目录形、上传/API 端点、fetch 相对目标不判定
# （fix33 延续）。
_NAMED68_RE = re.compile(
    r"(?:\bbuildModuleUrl\s*\("
    r"|\.\s*(?:readConfigUrl|loadSoundFont|pushPage)"
    r"\s*\("
    r"|\b(?:useGLTF|useTexture)(?:\s*\.\s*preload)?"
    r"\s*\("
    r"|\batlas\s*\.\s*io\s*\.\s*read\s*\("
    r"|\bfromUrls\s*\("
    r"|\bnew\s+ePub\s*\.\s*Book\s*\("
    r"|\.\s*flipBook\s*\("
    r"|\$\s*\.\s*mobile\s*\.\s*(?:loadPage|changePage)"
    r"\s*\("
    r"|\bAjax\s*\.\s*Updater\s*\(\s*[^,()]+,\s*"
    r"|\.\s*attr\s*\(\s*[\"'][^\"']*xlinkHref[\"']"
    r"\s*,\s*)"
    r"\s*" + _LITERAL)
# fromUrls 二参单列：一参分支先命中会吞掉二参形。
_NAMED68B_RE = re.compile(
    r"\bfromUrls\s*\(\s*[^,()]+,\s*" + _LITERAL)
_SEGMENT68_RE = re.compile(
    r"(?:\bnew\s+tt\s*\.\s*Map\s*\("
    r"|\bCesium\s*\.\s*Resource(?:\s*\.\s*fetch\w+)?"
    r"\s*\("
    r"|\btwgl\s*\.\s*createTextures\s*\("
    r"|\bnew\s+View360\s*\("
    r"|\bpannellum\s*\.\s*viewer\s*\("
    r"|\bnew\s+CI360Viewer\s*\("
    r"|\bSpotlight\s*\.\s*show\s*\("
    r"|\bJXSlider\s*\("
    r"|\bcroppie\s*\.\s*bind\s*\("
    r"|\.\s*kendoGrid\s*\("
    r"|\bDataManager\s*\("
    r"|\.\s*dataAdapter\s*\("
    r"|\bwebix\s*\.\s*ui\s*\("
    r"|\bviews\s*\.\s*create\s*\("
    r"|\bup\s*\.\s*render\s*\("
    r"|\bAmCharts\s*\.\s*makeChart\s*\("
    r"|\bFlowPaperViewer\s*\("
    r"|\.\s*(?:FlipBook|wowBook)\s*\("
    r"|\bpodlovePlayer\s*\("
    r"|\bPlot\s*\.\s*image\s*\("
    r"|\bImageMaterialProperty\s*\("
    r"|\bMaterial\s*\.\s*fromType\s*\("
    r"|\bassetsPath\s*(?:=|:)\s*\{)")
_KEY68_RE = re.compile(
    r"(?:\besriConfig\s*\.\s*assetsPath\s*=\s*)"
    + _LITERAL)
_ARRAY68_RE = re.compile(
    r"(?:\bspritespin\s*\(\s*\{[^}]*?\bsource\s*:\s*\["
    r"|\bquicklink\s*\.\s*listen\s*\(\s*\{[^}]*?"
    r"\burls\s*:\s*\["
    r"|\bAsset\s*\.\s*images\s*\(\s*\[)([^\]]*)\]")
# fix69 按名文件加载器续二十六（drei useLoader 二参/
# 数组、useFBX/useOBJ/useSTL、useEnvironment files、
# Environment/Stage/Image/Text JSX 属性、TroikaText
# font、SpinePlayer skeletonUrl/atlasUrl、SoundManager
# createSound、PhotoSwipe msrc、Fancybox thumb、
# Annotorious image、createImageAnnotator、JointJS
# Image.define xlinkHref、Flickity bgLazyLoad、
# Babylon SceneLoader Append/AppendAsync 单参、
# loader.add 二参/对象、assets.add、htmx setAttribute
# hx-get/hx-post、next/font localFont src/path、
# FontFace 裸 url()、swup.navigate、Turbolinks.visit、
# JSMpeg Player/VideoElement、MuiPlayer/NPlayer/
# TcPlayer/ckplayer/XGPlayer poster、Gifffer、
# setTrackByUrl、ASS、loadScore、data-* 懒加载属性、
# formAction/cite/longdesc/applet.code/spline.url
# 赋值）。名字形、变量形、服务层 url、上传/API
# 端点、SPA 路由、fetch 相对目标不判定
# （fix33 延续）。
_NAMED69_RE = re.compile(
    r"(?:\b(?:useFBX|useOBJ|useSTL"
    r"|createImageAnnotator)\s*\("
    r"|\bSceneLoader\s*\.\s*"
    r"(?:Append|AppendAsync|LoadAsync|ImportMeshAsync)"
    r"\s*\("
    r"|\bswup\s*\.\s*navigate\s*\("
    r"|\bTurbolinks\s*\.\s*visit\s*\("
    r"|\bJSMpeg\s*\.\s*Player\s*\("
    r"|\.\s*(?:setTrackByUrl|loadScore)\s*\("
    r"|\bnew\s+ASS\s*\()\s*" + _LITERAL)
# 二参单列：一参分支先命中会吞掉二参形。
_NAMED69B_RE = re.compile(
    r"(?:\buseLoader\s*\(\s*[^,()]+,\s*"
    r"|\bVideoElement\s*\(\s*[^,()]+,\s*"
    r"|\bloader\s*\.\s*add\s*\(\s*[^,()]+,\s*)"
    + _LITERAL
    + r"|\bFontFace\s*\(\s*[^,()]+,\s*"
    r"[\"\'`]url\(\s*([^)\"\']+?)\s*\)")
_SEGMENT69_RE = re.compile(
    r"(?:\buseEnvironment\s*\("
    r"|\bSpinePlayer\s*\("
    r"|\bSoundManager\s*\.\s*createSound\s*\("
    r"|\bPhotoSwipe\s*\("
    r"|\bFancybox\s*\.\s*show\s*\("
    r"|\bAnnotorious(?:\s*\.\s*init)?\s*\("
    r"|\bImage\s*\.\s*define\s*\("
    r"|\bFlickity\s*\("
    r"|\blocalFont\s*\("
    r"|\b(?:MuiPlayer|NPlayer|TcPlayer|ckplayer"
    r"|XGPlayer|TroikaText|Gifffer)\s*\("
    r"|\b(?:loader|assets)\s*\.\s*add\s*\()")
_KEY69_RE = re.compile(
    r"(?:\.\s*(?:formAction|cite|longdesc|bgLazyLoad)"
    r"\s*=\s*"
    r"|\bapplet\s*\.\s*code\s*=\s*"
    r"|\bspline\s*\.\s*url\s*=\s*"
    r"|\.\s*setAttribute\s*\(\s*"
    r"[\"\'](?:hx-get|hx-post|data-src|data-background"
    r"|environment-image)[\"\']\s*,\s*"
    r"|\bdata-(?:srcset|background-image-set"
    r"|background-image|background|bg|thumb|full"
    r"|flickity-lazyload|gifffer)\s*=\s*"
    r"|<Text\s+font\s*=\s*"
    r"|<Image\s+url\s*=\s*"
    r"|<Environment\s+files\s*=\s*"
    r"|<Stage\s+environment\s*=\s*)" + _LITERAL)
_ARRAY69_RE = re.compile(
    r"\buseLoader\s*\(\s*[^,()]+,\s*\[([^\]]*)\]")
# fix70 按名文件加载器续二十七（drei useVideoTexture/
# useFont/useKTX2/useNormalTexture/useMatcapTexture/
# useCubeTexture 数组、Svg/PositionalAudio/IKImage/
# IKVideo JSX、a-marker url、A-Frame sound/material
# 组件串、Syncfusion Maps shapeDataPath/imageUrl 与
# Diagram source、Kendo MediaPlayer media source/
# poster、DevExtreme dxMap iconSrc、G6 img、AMap.Icon
# image、go Picture source 赋值、Pixi Sound.from 与
# sound.add 二参、NutrientViewer document、UV.init
# manifest、Tify manifestUrl、GIF workerScript、Peaks
# dataUri、FusionCharts bgImage、exifr.parse、Webcam
# set_swf_url、loadVideoByUrl/loadVideo、Needle
# AssetReference.getOrCreate、Laya3D.load、ZXing
# decodeFromVideoUrl、WebAudioFont loadInstrument、
# Quill insertEmbed 三参、Summernote insertImage 二参、
# uploadcare fileFrom 二参、d3.queue defer 二参、
# Blazor loadBootResource 返回、Babylon
# createDefaultEnvironment environmentTexture、
# Excalibur FontSource、Foxit PDFUI file、ONLYOFFICE
# logo image、Plotly geojson、Cesium billboard image、
# Azure ImageLayer url、AG Charts background image、
# FullCalendar resources）。名字形、变量形、目录形、
# 模板形、上传/API 端点、fetch 相对目标不判定
# （fix33 延续）。
_NAMED70_RE = re.compile(
    r"(?:\b(?:useVideoTexture|useFont|useKTX2"
    r"|useNormalTexture|useMatcapTexture)\s*\("
    r"|\bexifr\s*\.\s*parse\s*\("
    r"|\bWebcam\s*\.\s*set_swf_url\s*\("
    r"|\.\s*(?:loadVideoByUrl|loadVideo"
    r"|loadInstrument|decodeFromVideoUrl)\s*\("
    r"|\bAssetReference\s*\.\s*getOrCreate\s*\("
    r"|\bLaya3D\s*\.\s*load\s*\("
    r"|\bSound\s*\.\s*from\s*\("
    r"|\bnew\s+(?:\w+\s*\.\s*)?FontSource\s*\()"
    r"\s*" + _LITERAL)
# 二/三参单列：一参分支先命中会吞掉多参形。
_NAMED70B_RE = re.compile(
    r"(?:\bsound\s*\.\s*add\s*\(\s*[^,()]+,\s*"
    r"|\buploadcare\s*\.\s*fileFrom\s*\("
    r"\s*[^,()]+,\s*"
    r"|\.\s*defer\s*\(\s*[^,()]+,\s*"
    r"|\bsummernote\s*\(\s*[^,()]+,\s*"
    r"|\binsertEmbed\s*\(\s*[^,()]+,\s*"
    r"[^,()]+,\s*)" + _LITERAL
    + r"|\bloadBootResource\s*:\s*"
    r"(?:function\s*\([^)]*\)\s*\{\s*return\s+"
    r"|\([^)]*\)\s*=>\s*|\w+\s*=>\s*)" + _LITERAL)
_SEGMENT70_RE = re.compile(
    r"(?:\bnew\s+(?:Maps|Diagram|GIF|FusionCharts|Tify"
    r"|PDFUI|AblePlayer)\s*\("
    r"|\.\s*(?:kendoMediaPlayer|dxMap|node)\s*\("
    r"|\bAMap\s*\.\s*Icon\s*\("
    r"|\bNutrientViewer\s*\.\s*load\s*\("
    r"|\bUV\s*\.\s*init\s*\("
    r"|\bPeaks\s*\.\s*init\s*\("
    r"|\bDocsAPI\s*\.\s*DocEditor\s*\("
    r"|\bPlotly\s*\.\s*newPlot\s*\("
    r"|\.\s*billboard\s*=\s*\{"
    r"|\batlas\s*\.\s*layer\s*\.\s*ImageLayer\s*\("
    r"|\bAgCharts\s*\.\s*create\s*\("
    r"|\bFullCalendar\s*\.\s*Calendar\s*\("
    r"|\.\s*createDefaultEnvironment\s*\()")
_KEY70_RE = re.compile(
    r"(?:(?:\.\s*source\s*=\s*"
    r"|<Svg\s+src\s*=\s*"
    r"|<PositionalAudio\s+url\s*=\s*"
    r"|<IK(?:Image|Video)\s+path\s*=\s*"
    r"|<a-marker\s+url\s*=\s*)" + _LITERAL
    + r"|\bsound\s*=\s*[\"']src:\s*url\(\s*"
    r"([^)\"']+?)\s*\)"
    r"|\bmaterial\s*=\s*[\"']src:\s*"
    r"([^\"';]+?)[\"';])")
_ARRAY70_RE = re.compile(
    r"\buseCubeTexture\s*\(\s*\[([^\]]*)\]")
# fix71 按名文件加载器续二十八（Peaks mediaUrl、a-nft
# url、8thwall imageTargetData 数组、kepler
# addDataToMap data、dash addTextTrack、shaka
# addTextTrackAsync、Pixi Spritesheet 二参、Phaser
# load.textureAtlas 二/三参、Tesseract.recognize
# langPath/workerPath/corePath、sherpa
# createOfflineRecognizer model、ml5.poseNet 二参、
# workerize、toxicity.load 数组二参、OpenCV
# CascadeClassifier load、PlayCanvas
# loadSceneHierarchy/loadSceneSettings、A-Frame
# *-model 组件串）。名字形、变量形、目录形、模板形、
# 上传/API 端点、fetch 相对目标不判定（fix33 延续）。
_NAMED71_RE = re.compile(
    r"(?:\bworkerize\s*\("
    r"|\.\s*(?:addTextTrack|addTextTrackAsync"
    r"|loadSceneHierarchy|loadSceneSettings)\s*\("
    r"|\bCascadeClassifier\s*\([^)]*\)\s*"
    r"\.\s*load\s*\()\s*" + _LITERAL)
_NAMED71B_RE = re.compile(
    r"(?:\bSpritesheet\s*\(\s*[^,()]+,\s*"
    r"|\bml5\s*\.\s*poseNet\s*\(\s*[^,()]+,\s*)"
    + _LITERAL
    + r"|\.\s*textureAtlas\s*\(\s*[^,()]+,\s*"
    + _LITERAL + r"\s*,\s*" + _LITERAL)
_SEGMENT71_RE = re.compile(
    r"(?:\bPeaks\s*\.\s*init\s*\("
    r"|\.\s*addDataToMap\s*\("
    r"|\bTesseract\s*\.\s*recognize\s*\("
    r"|\bcreateOfflineRecognizer\s*\()")
_KEY71_RE = re.compile(
    r"<a-nft\s+url\s*=\s*" + _LITERAL
    + r"|\b(?:gltf|obj|ply|collada|fbx|stl|json|x3d"
    r"|vrml|3ds|amf|assimp|draco|ktx2|basis|meshopt"
    r"|usdz|reality)-model\s*=\s*[\"']"
    r"(?:src:\s*|obj:\s*)?([^\s\"';]+)"
    r"(?:\s*;\s*mtl:\s*([^\s\"';]+))?")
_ARRAY71_RE = re.compile(
    r"(?:\bimageTargetData\s*:\s*\[([^\]]*)\]"
    r"|\btoxicity\s*\.\s*load\s*\(\s*[^,()]+,\s*"
    r"\[([^\]]*)\])")
_MISC_REF_RE = re.compile(
    r"(?<![\w$.])(?:altimg|glyphref|definitionurl)\s*=\s*"
    + _ATTR_VALUE, re.IGNORECASE)
_DOCTYPE_RE = re.compile(
    r"<!DOCTYPE[^>]*?\b(?:SYSTEM|PUBLIC\s+"
    r"(?:\"[^\"]*\"|'[^']*'))\s+"
    r"(?:\"([^\"]+)\"|'([^']+)')", re.IGNORECASE)
_ANIMATE_TAG_RE = re.compile(r"<(?:animate|set)\b[^>]*>", re.IGNORECASE)
_META_IMAGE_KEYS = {"og:image", "og:image:url", "og:image:secure_url",
                    "twitter:image", "twitter:image:src",
                    "og:video", "og:video:url", "og:video:secure_url",
                    "og:audio", "og:audio:url", "og:audio:secure_url",
                    "twitter:player", "twitter:player:stream",
                    "msapplication-config", "msapplication-starturl",
                    "og:url", "og:see_also", "twitter:url",
                    "al:ios:url", "al:android:url", "al:web:url",
                    "al:windows:url", "thumbnail", "image", "url",
                    "identifier-url", "pin:media", "pin:url",
                    "music:song", "music:album", "music:musician"}
_ITEMPROP_MEDIA_KEYS = {"image", "video", "audio", "thumbnailurl",
                        "contenturl", "embedurl", "logo",
                        "downloadurl", "installurl", "screenshot",
                        "photo", "associatedmedia",
                        "primaryimageofpage", "url", "sameas"}
_JS_SCRIPT_TYPES = {"", "module", "text/javascript",
                    "application/javascript", "text/ecmascript",
                    "application/ecmascript"}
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
    root = ui2
    if path.startswith("/ui2/"):
        path = path[len("/ui2/"):]
        # /ui2/ 部署时由运行时副本 ui2-workbench 服务：源树
        # ui2-clean 的绝对引用对运行时树判定（sw.js 只在运行时
        # 树生成），无 sibling 时回落本树。
        runtime = ui2.parent / "ui2-workbench"
        root = runtime if runtime.is_dir() else ui2
        base = root
    elif path.startswith("/"):
        return None  # 后端绝对路由不在静态树内
    target = ((base or ui2) / path).resolve()
    try:
        target.relative_to(root.resolve())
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
        if match.group(1).lower() == "ping":
            # ping 是空格分隔 URL 列表，逐项判定。
            refs += [(url, None, False) for url in value.split()]
        else:
            refs.append((value, None,
                         match.group(1).lower() in _DIR_OK_ATTRS))
        if value.strip().lower().startswith("javascript:"):
            refs += [(ref, None, False) for ref in _js_literal_refs(
                unescape(value.strip()[len("javascript:"):]), depth)]
    if depth < 2:
        for match in _HANDLER_RE.finditer(html):
            refs += [(ref, None, False) for ref in _js_literal_refs(
                unescape(_attr_value(match)), depth)]
    for match in _DATA_REF_RE.finditer(html):
        refs.append((_attr_value(match), None, False))
    for match in _DATA_BGSET_RE.finditer(html):
        refs += [(url, None, False)
                 for url in _srcset_urls(_attr_value(match))]
    for match in _STIMULUS_URL_RE.finditer(html):
        refs.append((_attr_value(match), None, False))
    for match in _STIMULUS_FILE_VALUE_RE.finditer(html):
        refs.append((_attr_value(match), None, False))
    for match in _DATA_MAIN_RE.finditer(html):
        value = _attr_value(match).strip()
        if value and "." not in value.rsplit("/", 1)[-1]:
            value += ".js"  # RequireJS 入口无扩展名补 .js
        if value:
            refs.append((value, None, False))
    for match in _SSI_INCLUDE_RE.finditer(html):
        refs.append((next(g for g in match.groups()
                          if g is not None), None, False))
    for match in _MISC_REF_RE.finditer(html):
        refs.append((_attr_value(match), None, False))
    for pattern in (_CUSTOM_EL_RE, _SPLINE_VIEWER_RE,
                    _SCENE_ATTR_RE, _SPEC_ATTR_RE):
        for match in pattern.finditer(html):
            refs.append((_attr_value(match), None, False))
    for match in _AFRAME54_RE.finditer(html):
        for url in _css_refs(_attr_value(match)):
            refs.append((url, None, False))
    for match in _DOCTYPE_RE.finditer(html):
        refs.append((next(g for g in match.groups()
                          if g is not None), None, False))
    for match in _SRCSET_RE.finditer(html):
        refs += [(url, None, False)
                 for url in _srcset_urls(_attr_value(match))]
    refs += [(url, None, False) for url in _meta_refresh_refs(html)]
    for match in _LEGACY_TAG_RE.finditer(html):
        attrs = _tag_attrs(match.group(0))
        for name in _LEGACY_ATTRS[match.group(1).lower()]:
            if not attrs.get(name):
                continue
            values = (attrs[name].split(",") if name == "archive"
                      else [attrs[name]])
            for value in values:
                if not value.strip():
                    continue
                if name == "codebase":
                    refs.append((value.strip(), None, True))
                elif name in ("code", "archive") \
                        and attrs.get("codebase"):
                    refs.append((value.strip(), attrs["codebase"], False))
                else:
                    refs.append((value.strip(), None, False))
    for match in _PARAM_TAG_RE.finditer(html):
        attrs = _tag_attrs(match.group(0))
        pname = attrs.get("name", "").lower()
        if pname in ("movie", "src", "data", "url", "filename",
                     "archive", "code", "codebase", "source",
                     "object", "base", "href", "image", "jnlp_href",
                     "java_code", "java_codebase", "java_archive",
                     "java_object", "cache_archive", "poster",
                     "background", "pluginspage", "pluginurl",
                     "splashscreensource", "qtsrc",
                     "baseurl") \
                and attrs.get("value"):
            values = (attrs["value"].split(",")
                      if pname in ("archive", "java_archive",
                                   "cache_archive")
                      else [attrs["value"]])
            refs += [(v.strip(), None,
                      pname in ("codebase", "base", "java_codebase",
                                "baseurl"))
                     for v in values if v.strip()]
    for match in _PARAM_TAG_RE.finditer(html):
        attrs = _tag_attrs(match.group(0))
        if attrs.get("valuetype", "").strip().lower() == "ref" \
                and attrs.get("value"):
            refs.append((attrs["value"].strip(), None, False))
    for tag in _META_TAG_RE.findall(html):
        attrs = _tag_attrs(tag)
        key = (attrs.get("property") or attrs.get("name")
               or "").strip().lower()
        itemprop = attrs.get("itemprop", "").strip().lower()
        if (key in _META_IMAGE_KEYS
                or key.startswith("twitter:app:url")
                or itemprop in _ITEMPROP_MEDIA_KEYS
                or (key.startswith("msapplication-")
                    and key.endswith(("logo", "image")))) \
                and attrs.get("content"):
            refs.append((attrs["content"], None, False))
        if (key.startswith("citation_")
                and key.endswith("_url")
                or key in ("eprints.document_url",
                           "bepress_citation_pdf_url",
                           "prism.url")) \
                and attrs.get("content"):
            refs.append((attrs["content"], None, False))
        if key == "yandex-tableau-widget" \
                and attrs.get("content"):
            logo = re.search(r"logo=([^,;]+)",
                             attrs["content"])
            if logo:
                refs.append((logo.group(1).strip(),
                             None, False))
        if key == "apple-itunes-app" and attrs.get("content"):
            argument = re.search(r"app-argument=([^,]+)",
                                 attrs["content"])
            if argument:
                refs.append((argument.group(1).strip(), None, False))
        if key in ("msapplication-task", "msapplication-notification",
                   "msapplication-badge") \
                and attrs.get("content"):
            for part in attrs["content"].split(";"):
                if "=" not in part:
                    continue
                name, value = part.split("=", 1)
                if name.strip().lower() in (
                        "action-uri", "icon-uri") or name.strip().lower(
                        ).startswith("polling-uri"):
                    refs.append((value.strip(), None, False))
    for tag in _ANIMATE_TAG_RE.findall(html):
        attrs = _tag_attrs(tag)
        attr_name = attrs.get("attributename", "").strip().lower()
        if attr_name.startswith("xlink:"):
            attr_name = attr_name[len("xlink:"):]
        if attr_name not in _REF_PROPS.split("|") + ["srcset",
                                                     "imagesrcset"]:
            continue
        for name in ("values", "to", "from", "by"):
            for value in attrs.get(name, "").split(";"):
                if not value.strip():
                    continue
                if attr_name in ("srcset", "imagesrcset"):
                    refs += [(url, None, False)
                             for url in _srcset_urls(value)]
                elif attr_name == "ping":
                    refs += [(url, None, False)
                             for url in value.split()]
                else:
                    refs.append((value.strip(), None, False))
    # SVG 呈现属性 url(...)：fill/stroke/filter/clip-path/mask/
    # marker/cursor 的本地文件引用（style 属性另有 CSS 链判定）。
    for match in re.finditer(
            r"(?<![\w$.])(?:fill|stroke|filter|clip-path|mask|marker"
            r"|marker-start|marker-mid|marker-end|cursor)"
            r"\s*=\s*" + _ATTR_VALUE, html, re.IGNORECASE):
        refs += [(url, None, False)
                 for url in _css_refs(_attr_value(match))]
    return refs


def _markup_refs(markup: str, depth: int) -> list[str]:
    """JS 标记串内层引用（document.write/innerHTML 等共用）。"""
    if "<" not in markup:
        return []
    markup = markup.replace(chr(92) + chr(34), chr(34))
    markup = markup.replace(chr(92) + chr(39), chr(39))
    refs = []
    for ref, _sub, _dir in _collect_html_refs(
            unescape(markup), depth + 1):
        # 拼接残片（引号/模板占位）不可静态判定，跳过。
        if ref and not any(c in ref for c in "\"'`$+{}"):
            refs.append(ref)
    return refs


def _js_literal_refs(content: str, depth: int = 0) -> list[str]:
    """inline JS 字面导航/加载目标（script 块与 on* 处理属性共用）。"""
    # optional chaining 与普通成员访问同一加载语义，归一后判定。
    content = content.replace("?.", ".")
    refs: list[str] = []
    for pattern in (_SCRIPT_LOAD_RE, _NEW_URL_RE, _SCRIPT_NAV_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for pattern in (_SCRIPT_ASSIGN_RE, _SCRIPT_BRACKET_ASSIGN_RE,
                    _SCRIPT_SETATTR_RE, _REFLECT_SET_RE):
        for match in pattern.finditer(content):
            prop = next(g for g in match.groups()
                        if g is not None
                        and g.lower() in _REF_PROPS.split("|")
                        + ["style"]).lower()
            value = next(g for g in match.groups()[1:]
                         if g is not None and g.lower() != prop
                         and g not in ("NS",))
            if prop == "style":
                refs += _css_refs(value)
            elif prop in ("srcset", "imagesrcset"):
                refs += _srcset_urls(value)
            elif prop == "ping":
                refs += value.split()  # ping 是空格分隔 URL 列表
            else:
                refs.append(value)
    for match in _DEFINE_PROP_RE.finditer(content):
        prop = match.group(1).lower()
        value = next(g for g in match.groups()[1:] if g is not None)
        if prop in ("srcset", "imagesrcset"):
            refs += _srcset_urls(value)
        elif prop == "ping":
            refs += value.split()
        else:
            refs.append(value)
    for match in _DEFINE_PROPS_RE.finditer(content):
        for entry in _DEFINE_PROPS_ENTRY_RE.finditer(match.group(1)):
            prop = (entry.group(1) or entry.group(2)).lower()
            value = next(g for g in entry.groups()[2:]
                         if g is not None)
            if prop in ("srcset", "imagesrcset"):
                refs += _srcset_urls(value)
            elif prop == "ping":
                refs += value.split()
            else:
                refs.append(value)
    # CSS-in-JS：style 赋值/setProperty/animate 关键帧/
    # replaceSync 构造样式表内的 url()/@import 本地目标。
    for pattern in (_STYLE_ASSIGN_RE, _REPLACE_SYNC_RE):
        for match in pattern.finditer(content):
            refs += _css_refs(next(g for g in match.groups()
                                   if g is not None))
    for match in _SET_PROPERTY_RE.finditer(content):
        refs += _css_refs(next(g for g in match.groups()[3:]
                               if g is not None))
    for match in _ANIMATE_RE.finditer(content):
        segment = content[match.end():match.end() + 600].split(";")[0]
        for lit in _LITERAL_FIND_RE.finditer(segment):
            refs += _css_refs(next(g for g in lit.groups()
                                   if g is not None))
    for pattern in (_SHARE_RE, _NAV_CALL_RE,
                    _REFLECT_CONSTRUCT_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _RESOLVE_RE.finditer(content):
        ref = next(g for g in match.groups() if g is not None)
        if ref.startswith(("./", "../", "/")):
            refs.append(ref)
    for match in _FONTFACE_RE.finditer(content):
        source = next(g for g in match.groups()[3:] if g is not None)
        refs += _css_refs(source)
    refs += [next(g for g in m.groups() if g is not None)
             for m in _AUDIO_RE.finditer(content)]
    for match in _IMPORT_SCRIPTS_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(match.group(1))]
    # AMD/SystemJS 字面依赖：裸模块名由 paths/importmap 解析，
    # 只查相对/绝对路径与带扩展名的文件形。
    amd_refs = [next(g for g in m.groups() if g is not None)
                for match in _AMD_DEPS_RE.finditer(content)
                for m in _LITERAL_FIND_RE.finditer(match.group(1))]
    amd_refs += [next(g for g in m.groups() if g is not None)
                 for m in _AMD_SINGLE_RE.finditer(content)]
    refs += [ref for ref in amd_refs
             if ref.startswith(("./", "../", "/"))
             or ref.lower().endswith(
                 (".js", ".mjs", ".css", ".json", ".wasm", ".html"))]
    for pattern in (_PROTOCOL_HANDLER_RE, _NOTIFICATION_RE,
                    _CACHE_ADD_RE, _BASKET_RE, _PDFJS_RE, _HLS_RE):
        refs += [next(g for g in m.groups()[-3:] if g is not None)
                 for m in pattern.finditer(content)]
    for match in _PRESENTATION_RE.finditer(content):
        if match.group(1) is not None:
            refs += [next(g for g in m.groups() if g is not None)
                     for m in _LITERAL_FIND_RE.finditer(match.group(1))]
        else:
            refs.append(next(g for g in match.groups()[1:]
                             if g is not None))
    for match in _CACHE_ADDALL_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(match.group(1))]
    for match in _PRECACHE_RE.finditer(content):
        # fix47: 字符串条目与 {url:} 对象条目都是预缓存文件。
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _URL_PROP_RE.finditer(match.group(1))]
        # 只收数组位置的字符串条目，对象值（url/revision
        # 等）由上一行 url: 口径处理，不重复不误收。
        for lit in _LITERAL_FIND_RE.finditer(match.group(1)):
            before = match.group(1)[:lit.start()].rstrip()
            if not before or before[-1] in "[,":
                refs.append(next(
                    g for g in lit.groups() if g is not None))
    for pattern in (_LOADER_CALL_RE, _YEPNOPE_RE):
        for match in pattern.finditer(content):
            if match.group(1) is not None:
                refs += [next(g for g in m.groups() if g is not None)
                         for m in _LITERAL_FIND_RE.finditer(
                             match.group(1))]
            else:
                refs.append(next(g for g in match.groups()[1:]
                                 if g is not None))
    # Object.assign / jQuery attr/prop/css setter：引用属性与
    # style 对象内的 url() 本地目标。
    for match in _OBJECT_ASSIGN_RE.finditer(content):
        target, body = match.group(1), match.group(2)
        for entry in _OBJECT_ENTRY_RE.finditer(body):
            prop = (entry.group(1) or entry.group(2)).lower()
            value = next(g for g in entry.groups()[2:]
                         if g is not None)
            if "style" in target:
                refs += _css_refs(value)
            elif prop in _REF_PROPS.split("|"):
                if prop in ("srcset", "imagesrcset"):
                    refs += _srcset_urls(value)
                elif prop == "ping":
                    refs += value.split()
                else:
                    refs.append(value)
    for match in _JQUERY_ATTR_RE.finditer(content):
        prop = match.group(1).lower()
        value = next(g for g in match.groups()[1:] if g is not None)
        if prop in ("srcset", "imagesrcset"):
            refs += _srcset_urls(value)
        elif prop == "ping":
            refs += value.split()
        else:
            refs.append(value)
    for match in _JQUERY_ATTR_OBJ_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            prop = (entry.group(1) or entry.group(2)).lower()
            if prop in _REF_PROPS.split("|"):
                value = next(g for g in entry.groups()[2:]
                             if g is not None)
                if prop in ("srcset", "imagesrcset"):
                    refs += _srcset_urls(value)
                elif prop == "ping":
                    refs += value.split()
                else:
                    refs.append(value)
    for match in _JQUERY_CSS_RE.finditer(content):
        refs += _css_refs(next(g for g in match.groups()[3:]
                               if g is not None))
    for match in _JQUERY_CSS_OBJ_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            refs += _css_refs(next(g for g in entry.groups()[2:]
                                   if g is not None))
    # 样式表 JS：insertRule/addRule/sheet.replace/
    # registerProperty/KeyframeEffect 内的 url()/@import。
    for pattern in (_INSERT_RULE_RE, _SHEET_REPLACE_RE,
                    _REGISTER_PROP_RE):
        for match in pattern.finditer(content):
            refs += _css_refs(next(g for g in match.groups()
                                   if g is not None))
    for match in _ADD_RULE_RE.finditer(content):
        refs += _css_refs(next(g for g in match.groups()[3:]
                               if g is not None))
    for match in _KEYFRAME_EFFECT_RE.finditer(content):
        segment = content[match.end():match.end() + 600].split(";")[0]
        for lit in _LITERAL_FIND_RE.finditer(segment):
            refs += _css_refs(next(g for g in lit.groups()
                                   if g is not None))
    # 按名资产加载器本地目标（lottie/Rive/Howl/PDFObject/
    # swfobject/Unity/Phaser/PIXI/TextureLoader/CreateJS/
    # videojs/jwplayer/dash/shaka/workbox loadModule）。
    for pattern in (_LOTTIE_RE, _RIVE_RE, _PDFOBJECT_RE,
                    _SWFOBJECT_RE, _UNITY_RE, _LOADER_LOAD_RE,
                    _LOAD_FILE_RE, _PLAYER_SRC_RE, _JWPLAYER_RE,
                    _DASH_INIT_RE, _SHAKA_LOAD_RE, _LOAD_MODULE_RE,
                    _FEDCM_RE, _FEDERATED_RE, _OPEN_INDIRECT_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _PHASER_LOAD_RE.finditer(content):
        refs.append(next(g for g in match.groups()[3:]
                         if g is not None))
    for pattern in (_HOWL_RE, _PIXI_ASSETS_RE):
        for match in pattern.finditer(content):
            if match.group(1) is not None:
                refs += [next(g for g in m.groups() if g is not None)
                         for m in _LITERAL_FIND_RE.finditer(
                             match.group(1))]
            else:
                refs.append(next(g for g in match.groups()[1:]
                                 if g is not None))
    for match in _LOAD_MANIFEST_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _SRC_PROP_RE.finditer(match.group(1))]
    # System/RequireJS config 的 map/paths 值（baseUrl 是目录
    # 不判定；RequireJS paths 无扩展名时加载器补 .js）。
    for match in _SYSTEM_CONFIG_RE.finditer(content):
        for sub in _CONFIG_MAP_RE.finditer(match.group(1)):
            for lit in _LITERAL_FIND_RE.finditer(sub.group(1)):
                value = next(g for g in lit.groups()
                             if g is not None)
                if "/" in value or "." in value.rsplit("/", 1)[-1]:
                    refs.append(value)
    for match in _REQUIREJS_CONFIG_RE.finditer(content):
        for sub in _CONFIG_MAP_RE.finditer(match.group(1)):
            for entry in _OBJECT_ENTRY_RE.finditer(sub.group(1)):
                value = next(g for g in entry.groups()[2:]
                             if g is not None)
                if value and not value.startswith(
                        ("http:", "https:", "//")):
                    if "." not in value.rsplit("/", 1)[-1]:
                        value += ".js"
                    refs.append(value)
    # 按名资产加载器续（Babylon/Tone/Clappr/Vimeo/flv/
    # APlayer/WaveSurfer/map/Leaflet/OpenLayers/Cesium/
    # TensorFlow.js/ONNX/vegaEmbed/video.js sources/
    # backgroundFetch/addToCacheList）。瓦片模板含 {}
    # 占位不是文件，不判定。
    for match in _SCENE_IMPORT_RE.finditer(content):
        vals = [g for g in match.groups() if g is not None]
        refs.append(vals[-2] + vals[-1])
    for match in _SCENE_APPEND_RE.finditer(content):
        vals = [g for g in match.groups() if g is not None]
        refs.append(vals[-2] + vals[-1])
    for pattern in (_TONE_DIRECT_RE, _TONE_URL_RE, _CLAPPR_RE,
                    _VIMEO_RE, _FLV_RE, _WAVESURFER_RE,
                    _MAP_STYLE_RE, _MAP_CTOR_RE,
                    _LEAFLET_OVERLAY_RE, _OL_ICON_RE,
                    _CESIUM_LOAD_RE, _TF_RE, _ORT_RE, _VEGA_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for pattern in (_OL_URL_RE, _CESIUM_URL_RE):
        refs += [ref for ref in
                 (next(g for g in m.groups() if g is not None)
                  for m in pattern.finditer(content))
                 if "{" not in ref]
    for match in _TONE_URLS_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            refs.append(next(g for g in entry.groups()[2:]
                             if g is not None))
    for match in _APLAYER_RE.finditer(content):
        segment = content[match.end():match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() \
                    in ("url", "cover"):
                refs.append(next(g for g in entry.groups()[2:]
                                 if g is not None))
    for match in _LEAFLET_ICON_RE.finditer(content):
        segment = content[match.end():match.end() + 400].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "iconurl", "shadowurl", "iconretinaurl",
                    "shadowretinaurl"):
                refs.append(next(g for g in entry.groups()[2:]
                                 if g is not None))
    for match in _VIDEOJS_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _SRC_PROP_RE.finditer(match.group(1))]
    for match in _BGFETCH_RE.finditer(content):
        if match.group(1) is not None:
            refs += [next(g for g in m.groups() if g is not None)
                     for m in _LITERAL_FIND_RE.finditer(
                         match.group(1))]
        else:
            refs.append(next(g for g in match.groups()[1:]
                             if g is not None))
    for match in _ADDTOCACHE_RE.finditer(content):
        body = match.group(1)
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _URL_PROP_RE.finditer(body)]
        refs += [next(g for g in m.groups() if g is not None)
                 for m in re.finditer(
                     r"(?:\[|,)\s*" + _LITERAL, body)]
    # PaymentRequest supportedMethods：basic-card 等标识符不是
    # 路径，只查路径形（支付处理页 URL）。
    for match in _PAYMENT_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    if depth < 2:
        for pattern in (_SET_HTML_RE, _EXEC_INSERT_HTML_RE,
                        _SRCDOC_ASSIGN_RE, _SETATTR_SRCDOC_RE,
                        _JQUERY_MARKUP_RE, _PARSE_HTML_RE):
            for match in pattern.finditer(content):
                markup = next(g for g in match.groups()
                              if g is not None)
                refs += _markup_refs(markup, depth)
        for match in _LIT_TEMPLATE_RE.finditer(content):
            refs += _markup_refs(match.group(1), depth)
        for pattern in (_MARKUP_ASSIGN_RE, _PARSE_FROM_STRING_RE):
            for match in pattern.finditer(content):
                markup = next(g for g in match.groups()
                              if g is not None)
                refs += _markup_refs(markup, depth)
        for match in _INSERT_HTML_RE.finditer(content):
            markup = next(g for g in match.groups()[3:]
                          if g is not None)
            refs += _markup_refs(markup, depth)
        for match in _DOC_WRITE_RE.finditer(content):
            markup = next(g for g in match.groups() if g is not None)
            refs += _markup_refs(markup, depth)
        for match in _REFLECT_MARKUP_RE.finditer(content):
            markup = next(g for g in match.groups() if g is not None)
            refs += _markup_refs(markup, depth)
    # fix42 入口/配置赋值与遗留安装/导航本地目标。
    for pattern in (_CONFIG_ASSIGN_RE, _CONFIG_PROP_RE,
                    _GET_WORKER_URL_RE, _LEGACY_NAV_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for pattern in (_LEGACY_NAV_SECOND_RE, _HTMX_AJAX_RE):
        refs += [next(g for g in m.groups()[3:] if g is not None)
                 for m in pattern.finditer(content)]
    for match in _ADD_SEARCH_ENGINE_RE.finditer(content):
        refs += [next(g for g in match.groups()[:3]
                      if g is not None),
                 next(g for g in match.groups()[3:]
                      if g is not None)]
    for match in _INSTALL_TRIGGER_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            refs.append(next(g for g in entry.groups()[2:]
                             if g is not None))
    # fix43 按名文件加载器与配置段本地目标。
    for match in _NAMED_FILE_LOAD_RE.finditer(content):
        refs.append(next(g for g in match.groups()
                         if g is not None))
    for match in _BABYLON_ASSET_RE.finditer(content):
        # Sound/VideoTexture/PhotoDome 首参是名字，末字面
        # 才是文件；Texture/CubeTexture 首参即文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _TM_LOAD_RE.finditer(content):
        refs += [g for g in match.groups() if g is not None]
    for match in _JQUERY_LOAD_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        token = value.split()[0] if value.split() else ""
        # jQuery .load 片段形：带扩展名/路径才判定，裸词
        # 可能是事件名或后端路由，不判定。
        if token and ("." in token.rsplit("/", 1)[-1]
                      or "/" in token):
            refs.append(token)
    for match in _PAPA_PARSE_RE.finditer(content):
        segment = content[match.end():match.end() + 300] \
            .split(";")[0]
        if re.search(r"download\s*:\s*true", segment):
            refs.append(next(g for g in match.groups()
                             if g is not None))
    for match in _SPEECH_COMMANDS_RE.finditer(content):
        segment = content[match.end():match.end() + 600] \
            .split(";")[0]
        lits = [next(g for g in m.groups() if g is not None)
                for m in _LITERAL_FIND_RE.finditer(segment)]
        refs += lits[1:]  # 首字面是识别器类型，不是文件
    for ctor, keys in ((_PLAYER_CTOR_RE,
                        ("url", "src", "cover", "poster", "pic")),
                       (_DECK_LAYER_RE, ("data", "iconatlas")),
                       (_NOTIFICATION_CTOR_RE,
                        ("icon", "image", "badge")),
                       (_CONTENT_INDEX_RE, ("src",))):
        for match in ctor.finditer(content):
            segment = content[match.end():match.end() + 800] \
                .split(";")[0]
            for entry in _OBJECT_ENTRY_RE.finditer(segment):
                if (entry.group(1)
                        or entry.group(2)).lower() in keys:
                    value = next(
                        g for g in entry.groups()[2:]
                        if g is not None)
                    if "{" not in value:  # 瓦片模板不是文件
                        refs.append(value)
    # fix44 按名文件加载器续与配置段本地目标。
    for pattern in (_NAMED_LOAD44_RE, _P5_LOAD_RE,
                    _LOADER_ASYNC_RE, _FILE_PROP44_RE,
                    _LOCATE_FILE_RE, _JS_DOS_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _BOOK_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        if value.lower().endswith(".epub"):
            refs.append(value)
    for match in _RUFFLE_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        if value.lower().endswith(".swf"):
            refs.append(value)
    for match in _P5_SHADER_RE.finditer(content):
        vals = [g for g in match.groups() if g is not None]
        # fix46: 三字面形是 kaboom loadShader(name, vert,
        # frag)，首字面是名字不是文件；p5 双参两文件全收。
        third = re.match(r"\s*,\s*" + _LITERAL,
                         content[match.end():match.end() + 300])
        if third:
            refs += vals[1:] + [next(
                g for g in third.groups() if g is not None)]
        else:
            refs += vals
    for match in _BABYLON_TASK_RE.finditer(content):
        # 首参是任务名，末字面才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _BABYLON_MESH_TASK_RE.finditer(content):
        vals = [g for g in match.groups() if g is not None]
        refs.append(vals[-2] + vals[-1])
    for match in _MICROPIP_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        # 包名不是文件，只查路径/轮子形。
        if "/" in value or value.lower().endswith(
                (".whl", ".zip")):
            refs.append(value)
    for match in _SEGMENT44_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "src", "url", "cover_art_url", "skeleton",
                    "atlas"):
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    for match in _ASSETS_BUNDLE_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(4)):
            refs.append(next(g for g in entry.groups()[2:]
                             if g is not None))
    for match in _CHEERPJ_MAIN_RE.finditer(content):
        segment = content[match.end():match.end() + 400] \
            .split(";")[0]
        lits = [next(g for g in m.groups() if g is not None)
                for m in _LITERAL_FIND_RE.finditer(segment)]
        refs += lits[1:]  # 首字面是主类名，不是文件
    for match in _BITMOVIN_RE.finditer(content):
        segment = content[match.end():match.end() + 600] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "dash", "hls", "smooth", "poster"):
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    # fix45 按名文件加载器续二与配置段本地目标。
    for pattern in (_NAMED_LOAD45_RE, _FILE_PROP45_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _KABOOM_RE.finditer(content):
        # 首参是资源名，末字面才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _SEGMENT45_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src", "source", "data", "file",
                    "image"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value:  # 瓦片模板不是文件
                    refs.append(value)
    for match in _OSD_TILES_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(
                     match.group(1))]
    for match in _OSD_OPEN_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        if value.lower().endswith((".dzi", ".xml")):
            refs.append(value)
    # fix46 按名文件加载器续三与后缀门通用 load/open。
    for pattern in (_NAMED_LOAD46_RE, _FILE_PROP46_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _KABOOM46_RE.finditer(content):
        # 首参是资源名，其余字面才是文件。
        refs += [g for g in match.groups()
                 if g is not None][1:]
    for match in _SUFFIX_LOAD_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        if value.split("?")[0].split("#")[0].lower().endswith(
                (".splinecode", ".riv", ".lottie", ".glb",
                 ".gltf", ".fbx", ".usdz", ".epub", ".pdf",
                 ".m3u8", ".mpd", ".kml", ".gpx",
                 ".geojson", ".topojson", ".musicxml",
                 ".mxl", ".mid", ".midi", ".gp", ".gp3",
                 ".gp4", ".gp5", ".tflite", ".onnx",
                 ".docx", ".xlsx", ".pptx", ".odt",
                 ".ods", ".odp", ".rtf", ".ifc",
                 ".splat", ".ksplat",
                 ".png", ".jpg", ".jpeg", ".gif",
                 ".webp", ".svg", ".avif", ".mp3",
                 ".wav", ".ogg", ".m4a", ".flac",
                 ".mp4", ".webm", ".mov", ".obj",
                 ".stl", ".ply", ".dae", ".3ds",
                 ".wrl", ".vrm", ".pmx", ".vmd",
                 ".hdr", ".exr", ".ktx2", ".dds",
                 ".tga", ".woff", ".woff2", ".ttf",
                 ".otf", ".zip", ".wasm", ".csv",
                 ".arrow", ".parquet", ".shp", ".dbf",
                 ".tif", ".tiff", ".nes", ".gb",
                 ".gba", ".sfc", ".smc", ".moc3",
                 ".skel", ".ink", ".yarn", ".c3p",
                 ".swf", ".jar", ".txt", ".js",
                 ".css")):
            refs.append(value)
    for match in _SEGMENT46_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "path", "source", "arraybuffer", "json",
                    "file", "url"):
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    for pattern, suffixes in (
            (_PGLITE_RE, (".tar.gz", ".tgz")),
            (_SQLocal_RE, (".sqlite", ".sqlite3", ".db")),
            (_EXCAL_SOUND_RE,
             (".mp3", ".wav", ".ogg", ".m4a", ".flac")),
            (_UIPACKAGE_RE, (".fui",)),
            (_GET_DOC_RE, (".pdf",))):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if value.lower().endswith(suffixes):
                refs.append(value)
    for match in _ASYNC_DUCK_RE.finditer(content):
        refs.append(next(g for g in match.groups()
                         if g is not None))
    for match in _ML5_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        # 模型名（MobileNet 等）不是文件，只查路径/模型形。
        if "/" in value or value.lower().endswith(
                (".json", ".task", ".bin")):
            refs.append(value)
    for match in _LOAD_PACKAGE_RE.finditer(content):
        value = next(g for g in match.groups() if g is not None)
        # 包名不是文件，只查路径/轮子形。
        if "/" in value or value.lower().endswith(
                (".whl", ".zip")):
            refs.append(value)
    for match in _WASM_PATHS_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            refs.append(next(g for g in entry.groups()[2:]
                             if g is not None))
    # fix47 按名文件加载器续四。
    refs += [next(g for g in m.groups() if g is not None)
             for m in _NAMED_LOAD47_RE.finditer(content)]
    for match in _SEGMENT47_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src"):
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    for match in _MAP_STYLE_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        # 样式名/样式对象不是文件，只查 JSON 文件形。
        if value.split("?")[0].lower().endswith(".json"):
            refs.append(value)
    for match in _URI_SUFFIX_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if value.split("?")[0].lower().endswith(
                (".glb", ".gltf", ".b3dm", ".i3dm",
                 ".pnts", ".cmpt")):
            refs.append(value)
    for match in _LOAD_ANY_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    # fix48 按名文件加载器续五。
    refs += [next(g for g in m.groups() if g is not None)
             for m in _NAMED_LOAD48_RE.finditer(content)]
    for match in _ADD_IMAGE_RE.finditer(content):
        # 首参是图片名，第二参才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _SRC_CALL_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        # 通用 .src() 只查媒体文件形，名字/路由不判定。
        if value.split("?")[0].split("#")[0].lower().endswith(
                (".mp4", ".webm", ".mov", ".m3u8", ".mpd",
                 ".mp3", ".wav", ".ogg", ".m4a", ".flac")):
            refs.append(value)
    refs += [next(g for g in m.groups() if g is not None)
             for m in _FILE_PROP48_RE.finditer(content)]
    for match in _SEGMENT48_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "source", "image", "src"):
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    # fix49 按名文件加载器续六。
    refs += [next(g for g in m.groups() if g is not None)
             for m in _NAMED_LOAD49_RE.finditer(content)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _EJS_ASSIGN_RE.finditer(content)]
    for match in _FILE_PROP49_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        # 通用属性名只查文件形，名字/路由不判定。
        if value.split("?")[0].split("#")[0].lower().endswith(
                (".json", ".xml", ".m3u8", ".mpd", ".flv",
                 ".mp4", ".webm", ".mov", ".gp", ".gp3",
                 ".gp4", ".gp5", ".musicxml", ".mxl")):
            refs.append(value)
    for match in _URLS_ARRAY_RE.finditer(content):
        for entry in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in entry.groups()
                         if g is not None)
            # WebFont custom urls 只查样式表，ICE urls 不判定。
            if value.split("?")[0].lower().endswith(".css"):
                refs.append(value)
    for match in _LOAD_ARRAY_RE.finditer(content):
        for entry in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in entry.groups()
                         if g is not None)
            if value.split("?")[0].split("#")[0].lower() \
                    .endswith(
                        (".png", ".jpg", ".jpeg", ".gif",
                         ".webp", ".svg", ".avif", ".mp3",
                         ".wav", ".ogg", ".m4a", ".flac",
                         ".mp4", ".webm", ".mov", ".glb",
                         ".gltf", ".fbx", ".obj", ".stl",
                         ".ply", ".hdr", ".exr", ".ktx2",
                         ".js", ".css")):
                refs.append(value)
    # fix50 按名文件加载器续七。
    refs += [next(g for g in m.groups() if g is not None)
             for m in _NAMED_LOAD50_RE.finditer(content)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _FILE_PROP50_RE.finditer(content)]
    refs += [next(g for g in m.groups() if g is not None)
             for m in _DATASOURCE_URL_ASSIGN_RE.finditer(
                 content)]
    for match in _REGISTER_FILE_URL_RE.finditer(content):
        # 首参是注册名，第二参才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _PHASER50_RE.finditer(content):
        # 首参是资源名，第二参才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _PHASER_PAIR50_RE.finditer(content):
        # 首参是资源名，其余两参都是文件。
        refs += [g for g in match.groups()
                 if g is not None][1:]
    for match in _SEGMENT50_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "rom"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value:  # 瓦片模板不是文件
                    refs.append(value)
    for match in _HOWL_ARRAY50_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(
                     match.group(1))]
    for pattern, suffixes in (
            (_SET_DATA50_RE, (".json", ".csv", ".xml")),
            (_TABLE50_RE,
             (".arrow", ".parquet", ".csv", ".json"))):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if value.split("?")[0].split("#")[0].lower() \
                    .endswith(suffixes):
                refs.append(value)
    # fix51 按名文件加载器续八。
    for match in _NAMED_LOAD51_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        # loadRemote 裸资源名不判定，路径/文件形才收。
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for pattern, suffixes in (
            (_GEOJSON51_RE, (".geojson", ".json")),
            (_SPEC51_RE, (".yaml", ".yml", ".json")),
            (_LAYA_SCENE51_RE, (".json", ".scene")),
            (_VOSK51_RE, (".tar.gz", ".tgz", ".zip")),
            (_SHIKI51_RE, (".json",)),
            (_ATTACH51_RE,
             (".duckdb", ".db", ".sqlite", ".sqlite3"))):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if value.split("?")[0].split("#")[0].lower() \
                    .endswith(suffixes):
                refs.append(value)
    refs += [next(g for g in m.groups() if g is not None)
             for m in _FILE_PROP51_RE.finditer(content)]
    for match in _GATED_PROP51_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        # csv 文本/loadUrl 端点不判定，只查文件形。
        if value.split("?")[0].split("#")[0].lower() \
                .endswith((".csv", ".json", ".xml")):
            refs.append(value)
    for match in _SEGMENT51_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "document", "initialdoc", "src",
                    "poster"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value:  # 瓦片模板不是文件
                    refs.append(value)
    for pattern in (_ACE51_RE, _BABYLON_GUI51_RE,
                    _RPG51_RE, _FS_PRELOAD51_RE):
        for match in pattern.finditer(content):
            # 首参是名字/父目录，末字面才是文件。
            refs.append([g for g in match.groups()
                         if g is not None][-1])
    for match in _DRAGON_ATLAS51_RE.finditer(content):
        refs += [g for g in match.groups()
                 if g is not None]
    for match in _SPRITESHEET51_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(
                     match.group(1))]
    for match in _MATHJAX51_RE.finditer(content):
        for entry in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in entry.groups()
                         if g is not None)
            # MathJax 组件名不判定，只查扩展文件形。
            if value.split("?")[0].lower().endswith(".js"):
                refs.append(value)
    # fix52 按名文件加载器续九。
    for match in _SEGMENT52_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src", "source", "data", "image",
                    "scenegraph", "elevationdata", "texture",
                    "dash", "hls", "smooth", "poster",
                    "cover", "pic", "file"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                # 瓦片模板/资源名不是文件。
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _VIDEO_URLS52_RE.finditer(content):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _LITERAL_FIND_RE.finditer(
                     match.group(1))]
    for pattern, suffixes in (
            (_LAYA3D52_RE, (".lh", ".lm", ".shader",
                            ".lmat", ".lani", ".lav")),
            (_TORRENT52_RE, (".torrent",)),
            (_MANIFEST52_RE, (".json",)),
            (_DASH_INIT52_RE, (".mpd", ".m3u8")),
            (_SCORE52_RE, (".mei", ".musicxml", ".mxl",
                           ".mid", ".midi"))):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if value.split("?")[0].split("#")[0].lower() \
                    .endswith(suffixes):
                refs.append(value)
    for pattern in (_LAZYLOAD52_RE, _BITMAP52_RE,
                    _BUZZ_TONE52_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _SAMPLER52_RE.finditer(content):
        segment = content[match.end():match.end() + 600] \
            .split(";")[0]
        for entry in _LITERAL_FIND_RE.finditer(segment):
            value = next(g for g in entry.groups()
                         if g is not None)
            if value.split("?")[0].lower().endswith(
                    (".mp3", ".wav", ".ogg", ".flac",
                     ".m4a", ".aac")):
                refs.append(value)
    for match in _PAIR52_RE.finditer(content):
        # 首参是名字，第二参才是文件。
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _PAIR2_52_RE.finditer(content):
        # 首参是名字，其余两参都是文件。
        refs += [g for g in match.groups()
                 if g is not None][1:]
    # fix53 按名文件加载器续十。
    for match in _SEGMENT53_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "src", "poster", "url", "mediaurl",
                    "datauri"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _PAIR53_RE.finditer(content):
        refs.append([g for g in match.groups()
                     if g is not None][-1])
    for match in _ROOTFILE53_RE.finditer(content):
        parts = [g for g in match.groups() if g is not None]
        refs.append(parts[-2] + parts[-1])
    for match in _NAMED53_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _L7_SOURCE53_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "{" not in value and value.split("?")[0].split("#")[0].lower().endswith(
                (".json", ".geojson", ".csv", ".tif",
                 ".tiff", ".png", ".jpg", ".jpeg",
                 ".webp", ".topojson")):
            refs.append(value)
    for match in _LOADFILES53_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            if (entry.group(1) or entry.group(2)).lower() \
                    == "src":
                refs.append(next(
                    g for g in entry.groups()[2:]
                    if g is not None))
    # fix54 按名文件加载器续十一。
    refs += [next(g for g in m.groups() if g is not None)
             for m in _NAMED54_RE.finditer(content)]
    for match in _IMAGE54_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if value.split("?")[0].split("#")[0].lower().endswith(
                (".png", ".jpg", ".jpeg", ".gif", ".webp",
                 ".svg", ".avif")):
            refs.append(value)
    for match in _SEGMENT54_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src", "thumb", "href", "source"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _PHASER_PAIR54_RE.finditer(content):
        refs += [g for g in match.groups()
                 if g is not None][1:]
    for match in _PHASER_TRIPLE54_RE.finditer(content):
        refs += [g for g in match.groups()
                 if g is not None][1:]
    # fix55 按名文件加载器续十二。
    for match in _NAMED55_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _PAIR55_RE.finditer(content):
        parts = [g for g in match.groups() if g is not None]
        if "loadBitmap" in match.group(0):
            refs.append(parts[-2] + parts[-1])
        else:
            # MMD 双参皆文件；Kiwi 首参是名字。
            refs += parts if "loadWithAnimation" in \
                match.group(0) else parts[1:]
    for pattern in (_IMPACT55_RE, _DYGRAPH55_RE,
                    _AWAY55_RE):
        refs += [next(g for g in m.groups() if g is not None)
                 for m in pattern.finditer(content)]
    for match in _SEGMENT55_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src", "poster", "icon",
                    "iconimagehref", "imageurl", "image",
                    "uri", "markerfile", "iconmapping"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix56 按名文件加载器续十三。
    for match in _NAMED56_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ARRAY56_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(match.lastindex)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _CRAFTY_AUDIO56_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT56_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "xml", "swf", "panorama", "preview",
                    "data", "url"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix57 按名文件加载器续十四。
    for match in _NAMED57_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ARRAY57_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(match.lastindex)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _SEGMENT57_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "src", "data", "dosboxurl",
                    "wasmurl", "mp3", "m4a", "oga", "ogv",
                    "webmv", "poster", "lrc", "style",
                    "fonturl", "pptxfileurl"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix58 按名文件加载器续十五。
    for match in _NAMED58_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SECOND58_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SYMBOL58_RE.finditer(content):
        value = match.group(1)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT58_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "manifest", "url", "style", "positivex",
                    "negativex", "positivey", "negativey",
                    "positivez", "negativez", "mesh",
                    "texture", "backgroundimage", "outline",
                    "source", "cover_art_url", "poster",
                    "dash", "hls", "smooth", "src",
                    "mediaurl", "datauri", "load"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix59 按名文件加载器续十六。
    for match in _NAMED59_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ARRAY59_RE.finditer(content):
        segment = next(g for g in match.groups()
                       if g is not None)
        for lit in _LITERAL_FIND_RE.finditer(segment):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _SECOND59_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ASSIGN59_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT59_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "databasepath", "source", "src"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix60 按名文件加载器续十七。
    for match in _NAMED60_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _HEADJS60_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _ARRAY60_RE.finditer(content):
        segment = [g for g in match.groups()
                   if g is not None][-1]
        for lit in _LITERAL_FIND_RE.finditer(segment):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _SECOND60_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ALASQL60_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT60_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "url", "playlist", "topojsonurl",
                    "basetexture", "heighttexture",
                    "yep", "nope", "both"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
        for array in _YEP_ARRAY60_RE.finditer(segment):
            for lit in _LITERAL_FIND_RE.finditer(
                    array.group(1)):
                value = next(g for g in lit.groups()
                             if g is not None)
                if "/" in value or "." in \
                        value.rsplit("/", 1)[-1]:
                    refs.append(value)
    # fix61 按名文件加载器续十八。
    for match in _NAMED61_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _HEADLOAD61_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _PAIR61_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _FILE_PROP61_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _EXT_PLUGINS61_RE.finditer(content):
        for entry in _OBJECT_ENTRY_RE.finditer(match.group(1)):
            value = next(
                g for g in entry.groups()[2:]
                if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _SPRITESHEET61_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _SEGMENT61_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "data", "iconatlas", "iconmapping",
                    "image", "mesh", "texture",
                    "elevationdata", "scenegraph",
                    "fontatlas", "url", "src", "source",
                    "cover", "poster", "pic", "mediaurl"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix62 按名文件加载器续十九。
    for match in _NAMED62_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _PAIR62_RE.finditer(content):
        value = [g for g in match.groups()
                 if g is not None][-1]
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ARRAY_PROP62_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _FILE_PROP62_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _ASSIGN62_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT62_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "path", "css", "url"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _VALUES62_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            value = next(
                g for g in entry.groups()[2:]
                if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    # fix63 按名文件加载器续二十。
    for match in _NAMED63_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _SEGMENT63_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "src", "hls", "dash", "mp4", "file",
                    "poster", "config"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
        for array in _ARRAY63_RE.finditer(segment):
            for lit in _LITERAL_FIND_RE.finditer(
                    array.group(1)):
                value = next(g for g in lit.groups()
                             if g is not None)
                if "/" in value or "." in \
                        value.rsplit("/", 1)[-1]:
                    refs.append(value)
    for pattern in (_JSX_ATTR63_RE, _BIND_ATTR63_RE,
                    _RENDERER63_RE, _LIT_PROP63_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _CREATE63_RE.finditer(content):
        segment = content[match.end():match.end() + 800] \
            .split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or entry.group(2)).lower() in (
                    "src", "href", "poster", "data",
                    "action"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix64 按名文件加载器续二十一。
    for pattern in (_LIT_ATTR64_RE, _RN_URI64_RE,
                    _NAMED64_RE, _SETPROP64_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for tag in _TAG64_RE.finditer(content):
        for match in _TAG_ATTR64_RE.finditer(tag.group(0)):
            value = next(g for g in match.groups()
                         if g is not None)
            if value.startswith("url(") and \
                    value.endswith(")"):
                value = value[4:-1].strip("'\" ")
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _TAILWIND64_RE.finditer(content):
        value = next(g for g in match.groups()
                     if g is not None)
        if "/" in value or "." in \
                value.rsplit("/", 1)[-1]:
            refs.append(value)
    for match in _CSS64_RE.finditer(content):
        for url in _URLFN64_RE.finditer(match.group(1)):
            value = next(g for g in url.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for pattern, keys in (
            (_SEGMENT64_RE,
             ("src", "href", "poster", "image", "data",
              "action", "source", "posterimage",
              "svgpath", "flash_swf_url",
              "silverlight_xap_url", "flash_url",
              "button_image_url", "swf", "path", "url")),
            (_BITMOVIN64_RE,
             ("dash", "hls", "poster", "progressive",
              "url")),
            (_LOAD64_RE,
             ("dash", "hls", "poster", "progressive"))):
        for match in pattern.finditer(content):
            segment = content[match.end():
                              match.end() + 800] \
                .split(";")[0]
            for entry in _OBJECT_ENTRY_RE.finditer(segment):
                if (entry.group(1) or
                        entry.group(2)).lower() in keys:
                    value = next(
                        g for g in entry.groups()[2:]
                        if g is not None)
                    if "{" not in value and (
                            "/" in value or "." in
                            value.rsplit("/", 1)[-1]):
                        refs.append(value)
    for match in _ARRAY64_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    # fix65 按名文件加载器续二十二。
    for pattern in (_NAMED65_RE, _KEY65_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for tag in _TAG65_RE.finditer(content):
        for match in _TAG_ATTR65_RE.finditer(tag.group(0)):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT65_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "source", "src", "path", "texture",
                    "zoomimage", "thumb", "large", "image",
                    "uri", "url", "data", "arraybuffer",
                    "json"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix66 按名文件加载器续二十三。
    for pattern in (_NAMED66_RE, _KEY66_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT66_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "panorama", "url", "fastaurl",
                    "indexurl", "src", "indexurl",
                    "suburl", "workerurl", "wasmurl",
                    "fonturl", "path", "soundfonturl",
                    "href", "srct", "image", "langpath",
                    "encoder", "decoder", "joiner",
                    "tokens", "model", "voice", "uri"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
        for array in re.finditer(
                r"\bfonts\s*:\s*\[([^\]]*)\]",
                segment):
            for lit in _LITERAL_FIND_RE.finditer(
                    array.group(1)):
                value = next(g for g in lit.groups()
                             if g is not None)
                if "/" in value or "." in \
                        value.rsplit("/", 1)[-1]:
                    refs.append(value)
        if "availableFonts" in segment:
            tail = segment.split(
                "availableFonts", 1)[1]
            for entry in _OBJECT_ENTRY_RE.finditer(tail):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY66_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    # fix67 按名文件加载器续二十四。
    for pattern in (_NAMED67_RE, _KEY67_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT67_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "src", "source", "url",
                    "wdosboxurl", "wasm", "mjs"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY67_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _PATHS67_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        if "paths" in segment:
            tail = segment.split("paths", 1)[1]
            for entry in _OBJECT_ENTRY_RE.finditer(tail):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    # fix68 按名文件加载器续二十五。
    for pattern in (_NAMED68_RE, _NAMED68B_RE,
                    _KEY68_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT68_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "src", "source", "url", "style",
                    "panorama", "basepath", "fallbackpath",
                    "folder", "read", "pdf", "pdffile",
                    "root", "image"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY68_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    # fix69 按名文件加载器续二十六。
    for pattern in (_NAMED69_RE, _NAMED69B_RE,
                    _KEY69_RE):
        for match in pattern.finditer(content):
            value = next(g for g in match.groups()
                         if g is not None)
            if "data-srcset" in match.group(0):
                value = value.split()[0] if value.split() \
                    else value
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT69_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "files", "environment", "skeletonurl",
                    "atlasurl", "url", "msrc", "thumb",
                    "image", "xlinkhref", "bglazyload",
                    "src", "path", "poster", "video",
                    "m3u8", "font", "datagifffer"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY69_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    # fix70 按名文件加载器续二十七。
    for pattern in (_NAMED70_RE, _NAMED70B_RE,
                    _KEY70_RE):
        for match in pattern.finditer(content):
            groups = [g for g in match.groups()
                      if g is not None]
            if not groups:
                continue
            value = groups[0].strip()
            if "{" not in value and (
                    "/" in value or "." in
                    value.rsplit("/", 1)[-1]):
                refs.append(value)
    for match in _SEGMENT70_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "shapedatapath", "imageurl", "source",
                    "poster", "iconsrc", "img", "image",
                    "document", "manifest", "manifesturl",
                    "workerscript", "datauri", "bgimage",
                    "environmenttexture", "file",
                    "geojson", "url", "resources"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY70_RE.finditer(content):
        for lit in _LITERAL_FIND_RE.finditer(
                match.group(1)):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    # fix71 按名文件加载器续二十八。
    for pattern in (_NAMED71_RE, _NAMED71B_RE,
                    _KEY71_RE):
        for match in pattern.finditer(content):
            for group in match.groups():
                if group is None:
                    continue
                value = group.strip()
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _SEGMENT71_RE.finditer(content):
        segment = content[match.end():
                          match.end() + 800].split(";")[0]
        for entry in _OBJECT_ENTRY_RE.finditer(segment):
            if (entry.group(1) or
                    entry.group(2)).lower() in (
                    "mediaurl", "data", "langpath",
                    "workerpath", "corepath", "model"):
                value = next(
                    g for g in entry.groups()[2:]
                    if g is not None)
                if "{" not in value and (
                        "/" in value or "." in
                        value.rsplit("/", 1)[-1]):
                    refs.append(value)
    for match in _ARRAY71_RE.finditer(content):
        body = next(g for g in match.groups()
                    if g is not None)
        for lit in _LITERAL_FIND_RE.finditer(body):
            value = next(g for g in lit.groups()
                         if g is not None)
            if "/" in value or "." in \
                    value.rsplit("/", 1)[-1]:
                refs.append(value)
    for match in _DYN_IMPORT_RE.finditer(content):
        ref = next(g for g in match.groups() if g is not None)
        # 裸 specifier 由 importmap 解析，不在静态树内判定。
        if ref.startswith(("./", "../", "/")):
            refs.append(ref)
    # CSS url() 形被文件属性规则原样收集时剥裹到内层目标
    # (backgroundImage:'url(pic.png)' 悬空误报 url(pic.png)
    # 本身, ci53033426177 fix38/39); 根目录形已被根+文件
    # joined 形覆盖时不单独判定 (SceneLoader.Append
    # ('assets/','scene.glb') 双报 assets/, fix40), 目录形
    # 单独出现 (decoder path) 仍判定。
    normalized: list[str] = []
    for ref in refs:
        stripped = ref.strip()
        if stripped.lower().startswith("url(") \
                and stripped.endswith(")"):
            normalized += _css_refs(stripped)
        else:
            normalized.append(ref)
    deduped = list(dict.fromkeys(normalized))
    return [ref for ref in deduped
            if not (ref.endswith("/") and any(
                other != ref and other.startswith(ref)
                for other in deduped))]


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
                integrity = data.get("integrity")
                if isinstance(integrity, dict):
                    refs += [k for k in integrity
                             if isinstance(k, str) and k]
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
        elif stype == "application/ld+json":
            try:
                data = json.loads(content)
            except ValueError:
                problems.append(f"{ui2.name} JSON-LD 不是合法 JSON")
                continue
            refs += _ld_json_refs(data)
        elif stype.endswith("template") or stype == "text/html":
            # 模板 script 内标记的本地引用（handlebars 等）。
            refs += _markup_refs(content, 0)
        elif stype in _JS_SCRIPT_TYPES:
            # Worker/register/addModule/new URL 目标必为文件，
            # 裸相对路径也查；外链/后端绝对路由由 _local_target 跳过。
            refs += _js_literal_refs(content)
            if stype == "module":
                for match in _MODULE_IMPORT_RE.finditer(content):
                    ref = next(g for g in match.groups()
                               if g is not None)
                    if ref.startswith(("./", "../", "/")):
                        refs.append(ref)
    # location.href 同时命中导航与 .href 赋值两形，去重防双报。
    return list(dict.fromkeys(refs))


def _ld_json_refs(node) -> list[str]:
    """JSON-LD image/logo 本地目标（str/列表/ImageObject 形）。"""
    refs: list[str] = []
    if isinstance(node, dict):
        context = node.get("@context")
        for item in (context if isinstance(context, list)
                     else [context]):
            if isinstance(item, str) and item:
                refs.append(item)
        for key, value in node.items():
            if key in ("image", "logo", "thumbnailUrl", "contentUrl",
                       "embedUrl", "screenshot", "photo",
                       "primaryImageOfPage", "associatedMedia",
                       "video", "audio", "downloadUrl",
                       "installUrl", "url", "target", "urlTemplate",
                       "mainEntityOfPage", "@id", "item",
                       "sameAs", "documentation", "license",
                       "releaseNotes", "softwareHelp",
                       "termsOfService", "discussionUrl",
                       "commentUrl", "citation",
                       "acquireLicensePage", "usageInfo",
                       "publishingPrinciples", "correctionsPolicy",
                       "ethicsPolicy", "masthead",
                       "ownershipFundingInfo", "diversityPolicy",
                       "verificationFactCheckingPolicy",
                       "actionableFeedbackPolicy",
                       "unnamedSourcesPolicy", "noBylinesPolicy",
                       "missionCoveragePrioritiesPolicy",
                       "thumbnail", "icon", "favicon", "poster",
                       "cover", "banner", "serviceUrl",
                       "merchantReturnLink", "prescribingInfo",
                       "isBasedOn", "isBasedOnUrl", "relatedLink",
                       "significantLink", "archivedAt"):
                items = value if isinstance(value, list) else [value]
                for item in items:
                    if isinstance(item, str) and item:
                        # license 等键可为名称（MIT）而非路径，
                        # 只查路径形；其余键恒为 URL 照查。
                        if key in ("license", "citation") and \
                                "/" not in item and \
                                "." not in item.rsplit("/", 1)[-1]:
                            continue
                        refs.append(item)
                    elif isinstance(item, dict):
                        refs += _ld_json_refs(item)
                        for sub in ("url", "contentUrl",
                                    "thumbnailUrl", "embedUrl",
                                    "downloadUrl", "installUrl",
                                    "@id", "urlTemplate", "target"):
                            if isinstance(item.get(sub), str) \
                                    and item[sub]:
                                refs.append(item[sub])
            else:
                refs += _ld_json_refs(value)
    elif isinstance(node, list):
        for item in node:
            refs += _ld_json_refs(item)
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
        if isinstance(items, dict):
            # 扩展 manifest icons 字典形 {"16": "icon16.png"}。
            for src in items.values():
                if isinstance(src, str) and src:
                    out.append((label, src))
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
    widgets = manifest.get("widgets")
    if isinstance(widgets, list):
        for entry in widgets:
            if isinstance(entry, dict):
                add("manifest widget icon", entry.get("icons"))
                add("manifest widget screenshot",
                    entry.get("screenshots"))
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
    # SSI include 在注释形里，剥注释前从 raw 单独扫（fix42）。
    sided_refs += [(next(g for g in m.groups() if g is not None),
                    None, False, True)
                   for m in _SSI_INCLUDE_RE.finditer(raw)]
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
        if not ((isinstance(icons, list) and icons)
                or (isinstance(icons, dict) and icons)):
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
        widgets = manifest.get("widgets")
        if isinstance(widgets, list):
            for entry in widgets:
                if isinstance(entry, dict):
                    page_refs.append(("widget ms_ac_template",
                                      entry.get("ms_ac_template")))
                    page_refs.append(("widget data",
                                      entry.get("data")))
        side_panel_chrome = manifest.get("side_panel")
        if isinstance(side_panel_chrome, dict):
            page_refs.append(("side_panel default_path",
                              side_panel_chrome.get("default_path")))
        serviceworker = manifest.get("serviceworker")
        if isinstance(serviceworker, dict):
            page_refs.append(("serviceworker src",
                              serviceworker.get("src")))
            page_refs.append(("serviceworker scope",
                              serviceworker.get("scope")))
        tab_strip = manifest.get("tab_strip")
        if isinstance(tab_strip, dict):
            home_tab = tab_strip.get("home_tab")
            if isinstance(home_tab, dict):
                page_refs.append(("tab_strip home_tab url",
                                  home_tab.get("url")))
        developer = manifest.get("developer")
        if isinstance(developer, dict):
            page_refs.append(("developer url",
                              developer.get("url")))
        page_refs.append(("homepage_url",
                          manifest.get("homepage_url")))
        related = manifest.get("related_applications")
        if isinstance(related, list):
            page_refs += [("related_application url",
                           entry.get("url"))
                          for entry in related
                          if isinstance(entry, dict)]
        note_taking = manifest.get("note_taking")
        if isinstance(note_taking, dict):
            page_refs.append(("note_taking new_note_url",
                              note_taking.get("new_note_url")))
        # 扩展 manifest 键与 tab_strip 新标签页本地文件。
        background = manifest.get("background")
        if isinstance(background, dict):
            page_refs.append(("background service_worker",
                              background.get("service_worker")))
            page_refs.append(("background page",
                              background.get("page")))
            scripts = background.get("scripts")
            if isinstance(scripts, list):
                page_refs += [("background script", item)
                              for item in scripts]
        content_scripts = manifest.get("content_scripts")
        if isinstance(content_scripts, list):
            for entry in content_scripts:
                if isinstance(entry, dict):
                    for kind in ("js", "css"):
                        items = entry.get(kind)
                        if isinstance(items, list):
                            page_refs += [
                                (f"content_script {kind}", item)
                                for item in items]
        war = manifest.get("web_accessible_resources")
        if isinstance(war, list):
            for entry in war:
                if isinstance(entry, dict):
                    resources = entry.get("resources")
                    if isinstance(resources, list):
                        page_refs += [
                            ("web_accessible_resource", item)
                            for item in resources]
                elif isinstance(entry, str):
                    page_refs.append(
                        ("web_accessible_resource", entry))
        for action_key in ("action", "browser_action",
                           "page_action"):
            action = manifest.get(action_key)
            if isinstance(action, dict):
                page_refs.append((f"{action_key} default_popup",
                                  action.get("default_popup")))
                icon = action.get("default_icon")
                if isinstance(icon, dict):
                    page_refs += [
                        (f"{action_key} default_icon", item)
                        for item in icon.values()]
                elif isinstance(icon, str):
                    page_refs.append(
                        (f"{action_key} default_icon", icon))
        page_refs.append(("options_page",
                          manifest.get("options_page")))
        options_ui = manifest.get("options_ui")
        if isinstance(options_ui, dict):
            page_refs.append(("options_ui page",
                              options_ui.get("page")))
        page_refs.append(("devtools_page",
                          manifest.get("devtools_page")))
        sandbox = manifest.get("sandbox")
        if isinstance(sandbox, dict):
            pages = sandbox.get("pages")
            if isinstance(pages, list):
                page_refs += [("sandbox page", item)
                              for item in pages]
        overrides = manifest.get("chrome_url_overrides")
        if isinstance(overrides, dict):
            page_refs += [(f"chrome_url_overrides {name}", item)
                          for name, item in overrides.items()]
        dnr = manifest.get("declarative_net_request")
        if isinstance(dnr, dict):
            rules = dnr.get("rule_resources")
            if isinstance(rules, list):
                page_refs += [
                    ("declarative_net_request rule",
                     entry.get("path"))
                    for entry in rules
                    if isinstance(entry, dict)]
        storage = manifest.get("storage")
        if isinstance(storage, dict):
            page_refs.append(("storage managed_schema",
                              storage.get("managed_schema")))
        for list_key, field in (("nacl_modules", "path"),
                                ("plugins", "path")):
            entries = manifest.get(list_key)
            if isinstance(entries, list):
                page_refs += [
                    (f"{list_key} {field}", entry.get(field))
                    for entry in entries
                    if isinstance(entry, dict)]
        app = manifest.get("app")
        if isinstance(app, dict):
            launch = app.get("launch")
            if isinstance(launch, dict):
                page_refs.append(("app launch local_path",
                                  launch.get("local_path")))
            app_bg = app.get("background")
            if isinstance(app_bg, dict):
                scripts = app_bg.get("scripts")
                if isinstance(scripts, list):
                    page_refs += [("app background script", item)
                                  for item in scripts]
        if isinstance(tab_strip, dict):
            new_tab = tab_strip.get("new_tab_button")
            if isinstance(new_tab, dict):
                page_refs.append(("tab_strip new_tab_button url",
                                  new_tab.get("url")))
        # fix42 manifest 余键本地文件（扩展/主题/语言包形）。
        sidebar = manifest.get("sidebar_action")
        if isinstance(sidebar, dict):
            page_refs.append(("sidebar_action default_panel",
                              sidebar.get("default_panel")))
            sidebar_icon = sidebar.get("default_icon")
            if isinstance(sidebar_icon, dict):
                page_refs += [("sidebar_action default_icon",
                               item)
                              for item in sidebar_icon.values()]
            else:
                page_refs.append(
                    ("sidebar_action default_icon", sidebar_icon))
        theme = manifest.get("theme")
        if isinstance(theme, dict) and isinstance(
                theme.get("images"), dict):
            for name, item in theme["images"].items():
                if isinstance(item, list):
                    page_refs += [(f"theme image {name}", entry)
                                  for entry in item]
                else:
                    page_refs.append((f"theme image {name}", item))
        user_scripts = manifest.get("user_scripts")
        if isinstance(user_scripts, dict):
            page_refs.append(("user_scripts api_script",
                              user_scripts.get("api_script")))
        dictionaries = manifest.get("dictionaries")
        if isinstance(dictionaries, dict):
            page_refs += [("dictionary", item)
                          for item in dictionaries.values()]
        default_locale = manifest.get("default_locale")
        if isinstance(default_locale, str) and default_locale:
            page_refs.append((
                "default_locale messages",
                f"_locales/{default_locale}/messages.json"))
        settings_overrides = manifest.get(
            "chrome_settings_overrides")
        if isinstance(settings_overrides, dict):
            page_refs.append(("chrome_settings homepage",
                              settings_overrides.get("homepage")))
            startup = settings_overrides.get("startup_pages")
            if isinstance(startup, list):
                page_refs += [("startup_page", item)
                              for item in startup]
            provider = settings_overrides.get("search_provider")
            if isinstance(provider, dict):
                page_refs.append(("search_provider favicon",
                                  provider.get("favicon_url")))
        input_components = manifest.get("input_components")
        if isinstance(input_components, list):
            for entry in input_components:
                if isinstance(entry, dict):
                    page_refs.append(("input_component input_view",
                                      entry.get("input_view")))
                    page_refs.append(("input_component options",
                                      entry.get("options_page")))
        file_browser = manifest.get("file_browser_handlers")
        if isinstance(file_browser, list):
            for entry in file_browser:
                if isinstance(entry, dict):
                    fb_icon = entry.get("default_icon")
                    if isinstance(fb_icon, dict):
                        page_refs += [("file_browser default_icon",
                                       item)
                                      for item in fb_icon.values()]
                    else:
                        page_refs.append(
                            ("file_browser default_icon", fb_icon))
        webview = manifest.get("webview")
        if isinstance(webview, dict) and isinstance(
                webview.get("partitions"), list):
            for entry in webview["partitions"]:
                if isinstance(entry, dict) and isinstance(
                        entry.get("accessible_resources"), list):
                    page_refs += [
                        ("webview accessible_resource", item)
                        for item in entry["accessible_resources"]]
        languages = manifest.get("languages")
        if isinstance(languages, dict):
            for entry in languages.values():
                if isinstance(entry, dict) and isinstance(
                        entry.get("chrome_resources"), dict):
                    page_refs += [
                        ("language chrome_resource", item)
                        for item in
                        entry["chrome_resources"].values()]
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
