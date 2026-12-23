"""ui2 文件区消费 scope.spaces：共享/私有入口导航，不回归旧账号区。

后端一 Space 一文件区（next-filespace-migrate）已在 list 响应
scope.spaces 下发 shared_path/private_path；本线前端只消费下发路径，
不自造 spaces/<sid> 路径。无 spaces 时旧账号区行为不变；viewer
共享只读、非成员 404 如实中文提示，不造假数据。
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# 懒加载拆分后渲染标签在 secondary chunk（settings/skills/profile
# island 编译产物），宿主钩子仍在 index：合并面等强断言，chunk
# 本身零后端路径（单接缝不因拆分放宽）。
SECONDARY = (ROOT / "ui2-workbench" / "assets" /
             "secondary-islands.js").read_text(encoding="utf-8")
SURFACE = INDEX + SECONDARY
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）


def test_adapter_file_endpoints_carry_space_paths():
    # read/download 回填逻辑路径（含 spaces/...），download 走带鉴权 blob
    assert '"/v1/files/content?path=" + enc(needId(path, "文件路径"))' in ADAPTER
    assert 'requestBlob("/v1/files/download?path="' in ADAPTER
    assert "readFileContent: readFileContent, saveFileContent: saveFileContent, downloadFile: downloadFile" in ADAPTER
    # upload 可指定目标目录（Space 共享/私有区），聊天附件旧调用不带目录不变
    assert "function uploadFile(file, dirPath)" in ADAPTER
    assert 'if (dirPath) fd.append("path", String(dirPath));' in ADAPTER
    # 搜索带当前 Space 提示（服务端验 membership），不带时旧行为
    assert 'qs += "&space_id=" + enc(spaceId);' in ADAPTER
    assert "function searchFiles(query, limit, spaceId)" in ADAPTER
    assert "function searchAllFiles(query, limit, spaceId)" in ADAPTER


def test_file_card_consumes_scope_spaces_entries():
    # 入口只认后端下发路径，不在前端拼 spaces/<sid>/shared
    assert "d.scope.spaces" in INDEX
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert "s.shared_path" in INDEX and "s.private_path" in INDEX
    assert "spaceRows" in INDEX
    assert '"spaces/" + s.space_id' not in INDEX
    assert "`spaces/${" not in INDEX
    # 当前 Space 优先并标注，其余所属 Space 亦列
    assert "spaceRows" in INDEX and "current" in INDEX
    assert "（当前空间）" in INDEX
    assert "共享区" in INDEX and "我的私有区" in INDEX
    # 第四批片C：文件卡 React island，设置·通用系统折叠内占位符挂载
    # settings 骨架槽位随 settings island 迁 secondary chunk（带空格）
    assert '"data-jc-card": "file"' in SECONDARY
    assert "fileCardHTML" not in SURFACE


def test_file_card_navigation_preview_download_upload():
    # 目录导航回填 rel_path，上级回入口根/旧账号区根
    # F-05: inline onclick 收编为 data-act + @dataset 占位符
    # 目录导航经 island bridge 回意图（fileNav 真函数保留）
    assert "async function fileNav(path)" in INDEX
    assert "function fileParent(p)" in INDEX
    cards = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
        encoding="utf-8")
    assert 'onAct("fileNav"' in cards and 'onAct("fileNavParent"' in cards
    # 预览/下载/上传到当前目录走 adapter 真接口
    assert "A.readFileContent(path)" in INDEX
    assert "A.downloadFile(path)" in INDEX
    assert "A.uploadFile(f,fileState.path||undefined)" in INDEX
    assert "上传到当前目录" in INDEX


def test_file_card_legacy_fallback_and_honest_errors():
    # 无 Space/旧数据：旧账号区口径明示，不造入口
    assert "后端未下发空间文件区（无所属空间或旧数据），保持旧账号区" in INDEX
    assert "无空间文件区，旧账号区口径" in INDEX
    # viewer 共享只读：标注 + 不给上传入口（后端 403 仍是权威）
    assert "只读成员，只能看和下载，不能上传" in INDEX
    assert "只读成员，不能上传" in INDEX
    assert 'st.scope.area==="shared"&&st.scope.space_role==="viewer"' in INDEX
    # 404 中文如实提示（非成员与不存在同形，不泄漏），原型不造假
    assert "你不是这个空间的成员" in INDEX
    # ci-ap 2026-12-23: 文案演进（770b31027 Hughes 批准「原型模式未连接后端」→「还没连接后端」），诚实语义不变：未连后端明示、文件区未读取、不显示假数据。
    assert "还没连接后端，文件区未读取，不显示假数据。" in INDEX
    # p35e 文件搜索带当前 Space 提示
    assert "A.searchFiles(q,10,curSpaceId())" in INDEX
