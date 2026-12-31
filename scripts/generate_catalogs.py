#!/usr/bin/env python3
"""Regenerate workbench catalogs from backend registries (beauty6-b15).

Same auto catch-up as the skill catalog (b14), for the other four
catalogues Hughes caught lagging behind the backend:

  tools          PLUGIN_TOOL_CATALOG (src/ai/tools/plugin_tools.py)
                 -> frontend/src/workbench/tool-catalog.ts
  chat channels  PLATFORMS (src/integrations/chat_adapters.py)
                 -> generated block in ui2-clean/index.html
  social         _REGISTRY (src/integrations/social_adapters.py)
                 -> 社媒 rows of APPS in ui2-clean/index.html,
                    in registry order, 小红书 last
  connect-apps   APPS presentation rows stay, but every backend
                 PROVIDERS service (connection_center.py), every
                 APP_WIRING id and every social id must be present;
                 ids unique, name/category/description non-empty.

Backend registries are the sole authority for membership.  Display
labels below are presentation only: a new backend entry without a
label fails loudly here, so frontend配套 lands in the same round
instead of silently staying invisible.  Never hand-edit the
generated outputs; run:

  python3 scripts/generate_catalogs.py          # rewrite outputs
  python3 scripts/generate_catalogs.py --check  # fail if stale
"""
import argparse
import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOL_OUT = ROOT / "frontend/src/workbench/tool-catalog.ts"
HOST = ROOT / "ui2-clean/index.html"

# id -> [display name, one-line description] (presentation only)
CHAT_LABELS = {
    "telegram": ["Telegram", "官方接口，免费"],
    "whatsapp_business": ["WhatsApp 企业", "官方企业接口"],
    "line": ["LINE", "泰/台/日常用"],
    "messenger": ["Messenger", "Facebook 消息"],
    "instagram_dm": ["Instagram 私信", "社媒私信"],
    "slack": ["Slack", "办公消息"],
    "discord": ["Discord", "社群"],
    "teams": ["Microsoft Teams", "办公消息"],
    "google_chat": ["Google Chat", "办公消息"],
    "dingtalk": ["钉钉", "国内办公"],
    "feishu": ["飞书", "国内办公"],
    "wecom": ["企业微信", "国内客户/内部"],
    "viber": ["Viber", "菲/缅常用"],
    "kakao": ["KakaoTalk", "韩国常用"],
    "zalo": ["Zalo", "越南常用"],
    "qq": ["QQ", "QQ 机器人"],
    "matrix": ["Matrix", "自托管开源"],
    "mattermost": ["Mattermost", "自托管开源"],
    "rocketchat": ["Rocket.Chat", "自托管开源"],
    "zulip": ["Zulip", "自托管开源"],
    "wechat_personal": ["微信个人号", "非官方桥，有封号风险"],
    "whatsapp_personal": ["WhatsApp 个人号", "非官方桥，有封号风险"],
    "signal": ["Signal", "非官方桥，默认关"],
    "imessage": ["iMessage", "无官方接口，默认关"],
}
# id -> [display name, description, colour, recommended]
SOCIAL_LABELS = {
    "facebook": ["Facebook", "主页帖子、评论与私信", "#1877f2", 1],
    "instagram": ["Instagram", "帖子、Reels 与私信", "#e1306c", 1],
    "threads": ["Threads", "帖子发布与互动", "#000000", 0],
    "tiktok": ["TikTok", "短视频发布与数据", "#000000", 0],
    "youtube": ["YouTube", "视频搜索与发布", "#ff0000", 0],
    "linkedin": ["LinkedIn", "职业主页帖子与互动", "#0a66c2", 0],
    "pinterest": ["Pinterest", "图钉发布与收藏", "#e60023", 0],
    "reddit": ["Reddit", "社区帖子与评论", "#ff4500", 0],
    "bluesky": ["Bluesky", "帖子发布与互动", "#0085ff", 0],
    "mastodon": ["Mastodon", "联邦宇宙帖子与互动", "#6364ff", 0],
    "x": ["X", "帖子搜索与发布（付费，充值先经你批准）", "#000000", 0],
    "xiaohongshu": ["小红书", "笔记发布与互动（无官方接口，内部浏览器，排最后）",
                    "#ff2442", 0],
}
# apps-ax: backend PROVIDERS without a presentation row yet get one
# appended from here (presentation only); Hughes installs then
# connects the real account, status stays honest not_connected.
APP_LABELS = {
    "woocommerce": ["WooCommerce", "电商", "店铺订单、商品与客户（官方 REST API 密钥）", "#7f54b3", 0],
    "freshdesk": ["Freshdesk", "客服", "工单与客户（官方 API Key）", "#25c16f", 0],
    "greenhouse": ["Greenhouse", "人事", "候选人与职位（官方 API Key）", "#24a47f", 0],
    "docusign": ["DocuSign", "法务", "电子签署与合同（官方 OAuth）", "#ffcc22", 0],
    "canvas": ["Canvas LMS", "教育", "课程、作业与成绩（官方访问令牌）", "#e72429", 0],
    "fitbit": ["Fitbit", "健康", "活动、心率与睡眠（官方 OAuth）", "#00b0b9", 0],
    "homeassistant": ["Home Assistant", "家居", "智能家居状态与控制（自托管开源，长期令牌）", "#41bdf5", 0],
    "mercury": ["Mercury", "财务", "账户与流水只读（官方 API 令牌）", "#5266eb", 0],
}
# backend PROVIDERS id -> APPS id where they differ
PROVIDER_APP_ID = {"google-drive": "drive"}


def _assign(root, relpath, name):
    tree = ast.parse((root / relpath).read_text(encoding="utf-8"))
    for node in tree.body:
        target = None
        if isinstance(node, ast.AnnAssign):
            target = getattr(node.target, "id", None)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = getattr(node.targets[0], "id", None)
        if target == name:
            return node.value
    raise SystemExit(f"{name} not found in {relpath}")


def tool_entries(root=ROOT):
    catalog = ast.literal_eval(
        _assign(root, "src/ai/tools/plugin_tools.py", "PLUGIN_TOOL_CATALOG"))
    return [[c["name"], c["grade"], c["description"],
             bool(c["available"])] for c in catalog]


def render_tools(root=ROOT):
    header = ("// Generated from PLUGIN_TOOL_CATALOG "
              "(src/ai/tools/plugin_tools.py): name, grade, description, "
              "available.\n// Regenerate: python3 "
              "scripts/generate_catalogs.py (guard: --check).\n"
              "export const TOOL_CATALOG: [string,string,string,boolean][] = ")
    return header + json.dumps(tool_entries(root), ensure_ascii=False) + ";\n"


def chat_platforms(root=ROOT):
    node = _assign(root, "src/integrations/chat_adapters.py", "PLATFORMS")
    rows = []
    for call in node.elts:  # _e(id, kind, official, ...)
        pid = ast.literal_eval(call.args[0])
        kind = ast.literal_eval(call.args[1])
        if pid not in CHAT_LABELS:
            raise SystemExit(
                f"chat platform {pid!r} has no display label; add it to "
                "CHAT_LABELS in scripts/generate_catalogs.py same round")
        rows.append([pid, kind] + CHAT_LABELS[pid])
    return rows


def social_ids(root=ROOT):
    registry = ast.literal_eval(
        _assign(root, "src/integrations/social_adapters.py", "_REGISTRY"))
    ids = [r["id"] for r in sorted(registry, key=lambda r: r["order"])]
    for pid in ids:
        if pid not in SOCIAL_LABELS:
            raise SystemExit(
                f"social platform {pid!r} has no display label; add it "
                "to SOCIAL_LABELS in scripts/generate_catalogs.py")
    return ids


def provider_ids(root=ROOT):
    node = _assign(root, "src/integrations/connection_center.py",
                   "PROVIDERS")
    return [PROVIDER_APP_ID.get(k.value, k.value) for k in node.keys]


def _host_array(host, name):
    match = re.search(r"const " + name + r"=\[(.*?)\];", host, re.S)
    if not match:
        raise SystemExit(f"const {name} not found in ui2-clean/index.html")
    return match, json.loads("[" + match.group(1) + "]")


def render_apps(host, root=ROOT):
    """APPS with 社媒 rows regenerated in backend registry order."""
    match, apps = _host_array(host, "APPS")
    wiring_match = re.search(r"const APP_WIRING=(\{.*?\});", host, re.S)
    wiring = json.loads(wiring_match.group(1)) if wiring_match else {}
    keep = [a for a in apps if a[2] != "社媒"]
    social = [[pid, SOCIAL_LABELS[pid][0], "社媒", SOCIAL_LABELS[pid][1],
               SOCIAL_LABELS[pid][2], SOCIAL_LABELS[pid][3]]
              for pid in social_ids(root)]
    have = {a[0] for a in keep}
    extra = [[pid] + APP_LABELS[pid] for pid in provider_ids(root)
             if pid not in have and pid in APP_LABELS]
    merged = keep + extra + social
    ids = [a[0] for a in merged]
    if len(ids) != len(set(ids)):
        raise SystemExit("APPS ids not unique")
    for row in merged:
        if len(row) != 6 or not all(str(row[i]).strip()
                                    for i in (0, 1, 2, 3)):
            raise SystemExit(f"APPS row incomplete: {row!r}")
    for pid in provider_ids(root) + list(wiring):
        if pid not in ids:
            raise SystemExit(
                f"backend service {pid!r} missing from APPS catalog; "
                "add its presentation row same round")
    rendered = "const APPS=" + json.dumps(merged, ensure_ascii=False) + ";"
    return host[:match.start()] + rendered + host[match.end():]


def render_channels(host, root=ROOT):
    rows = chat_platforms(root)
    groups = [("chat", "官方渠道"), ("self_hosted", "自托管渠道"),
              ("unofficial_bridge", "非官方桥（默认关）")]
    data = {kind: [r[2:] for r in rows if r[1] == kind]
            for kind, _ in groups}
    script = (
        "<script>/*聊天渠道目录生成渲染 scripts/generate_catalogs.py，"
        "勿手改*/(function(){var g="
        + json.dumps([[title, data[kind]] for kind, title in groups],
                     ensure_ascii=False)
        + ";function cards(c,grp){return '<div class=\"cards\">'+c.map("
        "function(x){return '<div class=\"card app-card\"><b>'+x[0]+"
        "'</b><p>'+x[1]+'</p><span class=\"jc-builtin-status\">"
        "<span class=\"jc-builtin-dot warn\" aria-hidden=\"true\"></span>未连接</span>"
        "<button type=\"button\" class=\"chip jc-chan-conn\" aria-label=\"连接 '+x[0]+'\" "
        "onclick=\"jcChannelConnect(\\\x27'+x[0]+'\\\x27,\\\x27'+grp+'\\\x27)\">连接</button></div>'}).join(\"\")+'</div>'}"
        "var h='<p class=\"sub\">聊天渠道管对话：贾维斯按你的规矩回，"
        "超规矩停下来问你，进出都看得见。还没连接账号；授权后在这里管。</p>'"
        "+g.map(function(s){return '<h3 class=\"jc-sec-h\">'+s[0]+' '"
        "+s[1].length+' 个</h3>'+cards(s[1],s[0])}).join(\"\")"
        "+'<p class=\"sub\">非官方桥有封号风险，默认关，"
        "绝不在你的真号上默认启用。</p>';"
        "[\"channelsWrap\",\"phChannelsWrap\"].forEach(function(id)"
        "{var e=document.getElementById(id);if(e)e.innerHTML=h})})();"
        "</script>")
    # ci55: gzip trim stripped the marker comment from the host
    # block; accept the bare generated script (var g=[["官方渠道")
    # too, regeneration restores the marker.
    pattern = re.compile(
        r"<script>(?:/\*聊天渠道目录(?:单源|生成)渲染.*?|"
        r"\(function\(\)\{var g=\[\[\"官方渠道\".*?)</script>", re.S)
    if not pattern.search(host):
        raise SystemExit("chat channels generated block not found")
    return pattern.sub(lambda _m: script, host, count=1)


def render_host(root=ROOT):
    host = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    return render_channels(render_apps(host, root), root)


def outputs(root=ROOT):
    return {TOOL_OUT: render_tools(root), HOST: render_host(root)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if any catalog is stale")
    args = parser.parse_args()
    stale = []
    for path, rendered in outputs().items():
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
        if current != rendered:
            stale.append(path)
            if not args.check:
                path.write_text(rendered, encoding="utf-8")
    counts = (f"tools {len(tool_entries())}, "
              f"chat {len(chat_platforms())}, social {len(social_ids())}")
    if args.check and stale:
        print("catalogs stale (" + counts + "); run: python3 "
              "scripts/generate_catalogs.py", file=sys.stderr)
        return 1
    print(("catalogs in sync (" if args.check else "wrote catalogs (")
          + counts + ")")
    return 0


if __name__ == "__main__":
    sys.exit(main())
