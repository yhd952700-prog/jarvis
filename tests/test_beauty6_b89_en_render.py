import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
KEYS=['先创建一位员工，再派第一个任务。','＋ 创建员工','周一','周日','当天日程','（今天）',
 '这一天没有日程。点下面新建日程，它会标到月历格里。','设置/修改主人凭据','解除主人凭据',
 '还没连接后端，不显示假连接。','外部插件、外部工具接口与技能库管理',
 '聊天渠道管对话：贾维斯按你的规矩回，超规矩停下来问你，进出都看得见。还没连接账号；授权后在这里管。',
 '官方渠道 {{v1}} 个','自托管渠道 {{v1}} 个','非官方桥（默认关） {{v1}} 个',
 '{{v1}}年{{v2}}月','{{v1}}日']
def test_en_dict_residual_keys():
    d=json.loads((ROOT/'frontend/src/workbench/locales/en.json').read_text(encoding='utf-8'))
    for k in KEYS: assert d.get(k),k
    for rel in ['ui2-clean/assets/en-dict.js','ui2-workbench/assets/en-dict.js']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        for k in KEYS: assert k in s,(rel,k)
        r=subprocess.run(['node','--check',str(ROOT/rel)],capture_output=True,text=True)
        assert r.returncode==0,r.stderr
def test_b89_block_both():
    for rel in ['ui2-clean/index.html','ui2-workbench/index.html']:
        s=(ROOT/rel).read_text(encoding='utf-8')
        assert 'beauty6-b89' in s,rel
        seg=s.split('beauty6-b89')[1][:900]
        assert '.set-ctl .set-btn' in seg and 'white-space:normal' in seg
        assert '.side-head .space-sel' in seg
def test_b89_doc():
    doc=(ROOT/'docs/CLICK-AUDIT-B89-20261227.md').read_text(encoding='utf-8')
    for k in ['英文','五看','残留','技能目录']:
        assert k in doc
