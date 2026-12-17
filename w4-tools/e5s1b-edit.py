#!/usr/bin/env python3
"""E5 子批 1 补丁：404 Bot 头像换图（画像 tab 内上传/删除头像图）。"""
from pathlib import Path

ROOT = Path("/home/hatch/workspace/recovery/YHD-s3-step2-wave4-e5")
WB = ROOT / "console-src/src/pages/Workbench.tsx"
JS = ROOT / "console/theme/jarvis-i18n.js"

def rep(path, old, new, count=1):
    t = path.read_text(encoding="utf-8")
    n = t.count(old)
    assert n == count, f"{path.name}: 命中 {n} 次（期望 {count}）：{old[:90]!r}"
    path.write_text(t.replace(old, new), encoding="utf-8")
    print(f"OK {path.name}: {old[:60]!r}")

# state
rep(WB, ' const[copiedIdx,setCopiedIdx]=useState(-1);',
    ' const[copiedIdx,setCopiedIdx]=useState(-1);\n const[avatarMsg,setAvatarMsg]=useState("");')

# helpers：插在 startRailResize 之后（文件末尾附近的助手区之后无锚点，改插在 copyMsg 后）
rep(WB, ' function collapseAll(){',
    ''' async function uploadAvatar(f:File){if(!sel)return;try{const fd=new FormData();fd.append("file",f);const r=await fetch(`/v1/workbench/bots/${sel.id}/avatar`,{method:"POST",credentials:"include",headers:authHeaders(),body:fd});if(!r.ok){let d="";try{const j=await r.json();d=j?.detail||""}catch{}throw new Error(d||"头像上传未成功，请稍后再试。")}const j=await r.json();setAvatarMsg("头像已换。");const nb=j.bot;if(nb)setBots(bs=>bs.map((x:any)=>x.id===sel.id?nb:x))}catch(e:any){setAvatarMsg(e.message||"头像上传未成功，请稍后再试。")}}
 async function deleteAvatar(){if(!sel)return;try{await api(`/v1/workbench/bots/${sel.id}/avatar`,{method:"DELETE"});setAvatarMsg("头像图已删，回到颜色+形状头像。");await loadBots()}catch(e:any){setAvatarMsg(e.message||"删除未成功，请稍后再试。")}}
 function collapseAll(){''')

# 画像 tab：插在 Bot 备注标题之前
rep(WB, '<h3>Bot 备注（仅本机保存）</h3>',
    '<h3>头像换图</h3><p className="a3-sub">传一张自己的图片做头像（PNG/JPG/GIF/WebP，2MB 以内）；删了图就回到颜色+形状头像。</p><div className="wb-page-actions"><input type="file" accept="image/png,image/jpeg,image/gif,image/webp" aria-label="选择头像图片" onChange={e=>{const f=e.target.files?.[0];if(f)uploadAvatar(f);e.target.value=""}}/><button className="wb-quiet-btn" onClick={deleteAvatar}>删头像图，回到颜色+形状</button></div>{avatarMsg&&<p role="status">{avatarMsg}</p>}<h3>Bot 备注（仅本机保存）</h3>')

# i18n DICT
NEW = {
    "头像换图": "Change avatar image",
    "传一张自己的图片做头像（PNG/JPG/GIF/WebP，2MB 以内）；删了图就回到颜色+形状头像。": "Upload your own picture as the avatar (PNG/JPG/GIF/WebP, under 2MB); delete it to go back to the color + shape avatar.",
    "选择头像图片": "Choose avatar image",
    "删头像图，回到颜色+形状": "Delete avatar image, back to color + shape",
    "头像已换。": "Avatar changed.",
    "头像图已删，回到颜色+形状头像。": "Avatar image deleted; back to the color + shape avatar.",
    "头像上传未成功，请稍后再试。": "Avatar upload failed. Please try again later.",
    "删除未成功，请稍后再试。": "Delete failed. Please try again later.",
}
t = JS.read_text(encoding="utf-8")
for k in NEW:
    assert f'"{k}"' not in t, f"已存在：{k}"
anchor = '    "默认": "Default",\n'
assert t.count(anchor) == 1
block = "".join(f'    "{k}": "{v}",\n' for k, v in NEW.items())
t = t.replace(anchor, anchor + block)
JS.write_text(t, encoding="utf-8")
print(f"DICT +{len(NEW)}")
print("E5S1B EDIT DONE")
