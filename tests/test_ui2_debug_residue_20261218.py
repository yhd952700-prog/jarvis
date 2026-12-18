"""P0 调试残留门控（Hughes 2026-12-18 追加）。

定版：桌面右下角桌面/手机切换开关是预览调试残留。正式安装版
（网关同源 live）绝无手动切换、按设备宽度自动呈现；单文件预览
如保留切换条须明示仅预览且不进安装包。原型徽标/Mock 同门控：
网关同源 ?live=0 不得关回原型。
"""
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
ADAPTER = (ROOT / "ui2-workbench" / "adapter.js").read_text(encoding="utf-8")


def test_modebar_hidden_by_default_and_preview_labelled():
    assert 'class="modebar" id="modebar" hidden' in INDEX
    assert ".modebar[hidden]{display:none}" in INDEX
    assert "仅预览" in INDEX  # 预览保留时明示仅预览


def test_modebar_removed_unless_standalone_preview():
    assert "const PREVIEW_ONLY=!!window.__JARVIS_STANDALONE__&&!LIVE;" in INDEX
    assert "if(PREVIEW_ONLY)mb.hidden=false;else mb.remove()" in INDEX


def test_proto_badge_only_in_preview_not_live():
    assert 'id="protoBadge" hidden' in INDEX
    assert "预览模式" in INDEX
    # 徽标放行条件是 PREVIEW_ONLY，不再是裸 !LIVE（正式版后端
    # 不可达时不得误显原型标识，走 liveBanner 诚实报错）
    assert 'typeof PREVIEW_ONLY!=="undefined"&&PREVIEW_ONLY' in INDEX
    assert 'typeof LIVE!=="undefined"&&!LIVE){var pb=' not in INDEX


def test_auto_presentation_by_width_and_setmobile_null_safe():
    # 自动呈现：matchMedia 640 监听驱动 setMobile（正式版唯一路径）
    assert 'matchMedia("(max-width:640px)")' in INDEX
    assert 'addEventListener("change",e=>setMobile(e.matches))' in INDEX
    # 正式版切换条节点已移除，setMobile 不得因缺钮抛错
    assert 'const _mbD=$("#mbD"),_mbM=$("#mbM");if(_mbD)' in INDEX
    assert '$("#mbD").classList' not in INDEX


def test_no_console_debug_residue():
    for bad in ("console.log", "console.debug", "debugger"):
        assert bad not in INDEX
        assert bad not in ADAPTER


def test_single_file_excluded_from_installer_payload():
    stage = (ROOT / "packaging" / "stage_payload.py").read_text(
        encoding="utf-8") if (ROOT / "packaging" / "stage_payload.py").exists() \
        else ""
    if stage:  # 稀疏检出可能无此文件；有则必须排除单文件预览
        assert 'extra_ignore=("build-single-file.py", "single-file.html")' in stage


def test_adapter_live_matrix():
    node = shutil.which("node")
    if not node:
        return
    harness = r"""
const fs=require("fs"),vm=require("vm");
const code=fs.readFileSync(process.argv[1],"utf8");
function page(search,pathname,protocol,hostname,standalone){
  const sandbox={window:standalone?{__JARVIS_STANDALONE__:true}:{},
    console,URLSearchParams,setTimeout,clearTimeout,AbortController,
    crypto:globalThis.crypto,
    location:{search,origin:protocol+"//"+hostname,pathname,protocol,hostname},
    localStorage:{getItem:()=>null,setItem:()=>{},removeItem:()=>{}},
    fetch:async()=>{throw new Error("no net")}};
  vm.createContext(sandbox);vm.runInContext(code,sandbox);
  return sandbox.window.JarvisAdapter.live;
}
console.log(JSON.stringify({
  gateway: page("","/ui2/","http:","127.0.0.1",false),
  gateway_live0: page("?live=0","/ui2/","http:","127.0.0.1",false),
  gateway_root_live0: page("?live=0","/","http:","192.168.1.9",false),
  standalone: page("","/preview.html","https:","example.com",true),
  standalone_live0: page("?live=0","/preview.html","https:","example.com",true),
  standalone_live1: page("?live=1","/preview.html","https:","example.com",true),
  file_proto: page("","/tmp/index.html","file:","",false),
}));
"""
    out = subprocess.run(
        [node, "-e", harness, str(ROOT / "ui2-workbench" / "adapter.js")],
        capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    d = json.loads(out.stdout.strip().splitlines()[-1])
    assert d["gateway"] is True
    assert d["gateway_live0"] is True       # 正式版不可关回原型 Mock
    assert d["gateway_root_live0"] is True
    assert d["standalone"] is False         # 单文件预览保持原型
    assert d["standalone_live0"] is False
    assert d["standalone_live1"] is True    # 预览显式接真后端仍可
    assert d["file_proto"] is False
