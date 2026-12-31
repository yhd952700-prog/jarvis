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
_PRECACHE_RE = re.compile(r"\bprecacheAndRoute\s*\(\s*\[([^\]]*)\]")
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
    r"|aseprite|glsl|text|json|xml|binary)\s*\(\s*"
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
                    _SCENE_ATTR_RE):
        for match in pattern.finditer(html):
            refs.append((_attr_value(match), None, False))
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
        refs += [next(g for g in m.groups() if g is not None)
                 for m in _URL_PROP_RE.finditer(match.group(1))]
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
                 ".gltf", ".fbx", ".usdz", ".epub", ".pdf")):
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
    for match in _DYN_IMPORT_RE.finditer(content):
        ref = next(g for g in match.groups() if g is not None)
        # 裸 specifier 由 importmap 解析，不在静态树内判定。
        if ref.startswith(("./", "../", "/")):
            refs.append(ref)
    # location.href 同时命中导航与 .href 赋值两形，去重防双报。
    return list(dict.fromkeys(refs))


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
