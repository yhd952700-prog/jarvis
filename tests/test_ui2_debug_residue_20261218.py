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
from _ui2_adapter import write_adapter as _write_adapter
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_no_modebar_or_proto_badge_residue():
    # 清理版基线（2.0.2 安装包入口）整删桌面/手机切换条与原型徽标：
    # 节点、样式、门控变量一律不在源 index，正式版无手动切换残留；
    # standalone 标记只由单文件构建注入，源 index 保持网关版。
    for bad in ("modebar", "protoBadge", "PREVIEW_ONLY", 'id="mbD"',
                'id="mbM"', "__JARVIS_STANDALONE__=true"):
        assert bad not in INDEX, bad


def test_mode_badge_honest_live_demo():
    # 真/演示标识改走地基徽标：常驻 modebar 位、随模式判定 live/demo，
    # 功能级真假由 features 注册表 featureState 给出，不冒充真实。
    assert "jcModeBadge" in INDEX
    assert "renderModeBadge" in INDEX
    assert 'dataset.jcMode = mode.live ? "live" : "demo"' in INDEX
    assert "featureState" in INDEX


def test_auto_presentation_by_width():
    # 自动呈现：matchMedia 640 初值 + change 监听驱动 setMobile，
    # 正式版唯一路径，无手动切换钮可缺失抛错。
    assert 'matchMedia("(max-width:640px)")' in INDEX
    assert "setMobile(__jcMq.matches)" in INDEX
    # 监听经 JarvisClean.on 单出口 + 旧浏览器 addListener 兜底
    assert 'JarvisClean.on(__jcMq,"change",function(e){setMobile(e.matches)})' in INDEX
    assert "__jcMq.addListener(function(e){setMobile(e.matches)})" in INDEX
    assert '$("#mbD")' not in INDEX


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


def test_adapter_live_matrix(tmp_path):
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
        [node, "-e", harness, str(_write_adapter(tmp_path))],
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
