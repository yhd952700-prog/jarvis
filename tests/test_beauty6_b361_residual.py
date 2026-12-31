import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b361_same_path_reload_guard_keep_list_both_index():
    for rel in ["ui2-clean/index.html", "ui2-workbench/index.html"]:
        s = (ROOT / rel).read_text(encoding="utf-8")
        assert "beauty6-b361" in s, rel
        # source == output must be blocked client-side, never overwrite source
        assert "normPath(cleanPath(state.src))===normPath(cleanPath(state.out))" in s, rel  # b362 normalized b363 quoted
        assert "来源和输出不能是同一个路径" in s, rel
        # reload is guarded against re-entry in both panels, focus kept
        assert s.count("if(state.loading)return") == 2, rel
        assert s.count("state.loading=true;render()") == 2, rel
        assert "刷新中…" in s, rel
        # catalog failure keeps the previous list instead of wiping it
        assert "清单刷新失败，已保留上次清单" in s, rel
        assert "state.jobs=null;state.err" not in s, rel
        assert "state.tools=null;state.err" not in s, rel


def test_b361_no_new_manager_186_kept():
    chk = (ROOT / "docs/MASTER-186-CHECKLIST-20261227.md").read_text(encoding="utf-8")
    assert "- [ ] 029" in chk


def test_b361_dual_doc():
    a = (ROOT / "ui2-clean/index.html").read_bytes()
    b = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert hashlib.md5(a).hexdigest() == hashlib.md5(b).hexdigest()
    doc = (ROOT / "docs/CLICK-AUDIT-B361-20261230.md").read_text(encoding="utf-8")
    for k in ["自首", "前科", "对手", "新加", "修了", "还剩", "186", "七帽", "自嘲清单",
              "承诺登记", "随机盲抽", "不加管家", "真接通", "判定层", "欠账", "满分",
              "吊死", "开源", "localStorage", "闭环日期", "还账", "前端入口", "叼死",
              "纸面交差直接炒", "逐家补回", "逐面换", "成本", "越界", "主人眼睛"]:
        assert k in doc, k
