"""Hughes 2026-12-18 预览版点击弹「打开失败…检查后端」回归。

根因面:
1. adapter oauthReturn(?code/?error)越过 standalone 直接进 live,
   预览/静态托管同源无后端,点击请求不存在的后端。
2. 旧存档 advancedConfig 嵌套错型(disabled_skills 字符串等)让
   advSummaryHTML .join 抛 TypeError,pick/openCreate 弹打开失败。
3. standalone 单文件未内联 rig 资产仍 fetch rig.json(预览 404)。
4. 原型模式错误文案不应提后端。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
ADAPTER = _adapter_text()  # index 内嵌段（F-02 旧 fork 已删）
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")


def test_standalone_oauth_return_never_live():
    assert "(oauthReturn && !standalone)" in ADAPTER
    # standalone 回跳形状参数被 scrub,不把 code 留在预览地址栏
    assert '["code", "error", "state"]' in ADAPTER
    # 显式 ?live=1 手动接真后端仍保留
    assert 'qs.get("live") === "1"' in ADAPTER


def test_advcfg_normalizes_nested_wrong_types():
    # 等强重定向（清理版入口）：旧 advCfgOf/_strArr 已退役，现行地基
    # normEmployee/normArr 在主脚本前归一嵌套错型——坏型隔离原件、
    # 数组字段补 []、预算数 finite 才保留，断言面不小于旧版。
    assert 'changed = normArr(st, "connected_apps", path + ".advancedConfig.skills_tools", bucket, changed);' in INDEX
    assert 'changed = normArr(st, "disabled_apps", path + ".advancedConfig.skills_tools", bucket, changed);' in INDEX
    assert 'isolate(bucket, path + ".advancedConfig", e.advancedConfig);' in INDEX
    assert 'isolate(bucket, path + ".advancedConfig.skills_tools", st);' in INDEX
    assert 'if (obj[field] != null) isolate(bucket, path + "." + field, obj[field]);' in INDEX
    assert 'isolate(bucket, path + ".notifyEvents", e.notifyEvents);' in INDEX
    assert "if (isFinite(n)) v.global = n;" in INDEX


def test_pick_open_create_self_heal_retry():
    # 等强重定向：旧 deepHealState/__ocHeal 已退役；F-06 后 bot-click
    # guard 并回 pick/openCreate 原函数 try/catch——抛错不锁页、明示
    # 可重试、renderAll 自愈重渲，任一坏 Bot/渲染不得锁死页面。
    assert 'catch(e){_btnErr("切换员工",e);try{renderAll()}catch(_){}}' in INDEX
    assert 'catch(e){_btnErr("打开创建",e);try{renderAll()}catch(_){}}' in INDEX
    assert "页面未锁定，可重试或切换其他员工" in INDEX
    assert "try{renderAll()}catch(_){}" in INDEX


def test_standalone_rig_no_fetch():
    # 等强重定向：清理版入口零 rig 资产引用、零外置脚本（adapter
    # 已内嵌），standalone 预览不可能再 fetch rig.json 404。
    assert "rig.json" not in INDEX
    assert "rig-engine" not in INDEX
    assert '<script src="' not in INDEX


def test_prototype_error_wording_no_backend():
    # 等强重定向：原型/演示文案只说未连接与未执行，绝不叫用户
    # 「检查后端」；模式徽标明示演示/本地数据。
    assert "检查后端" not in INDEX
    assert "消息先帮你记下了。连接一个模型后，它就能回复你、开始干活。" in INDEX
    assert "演示/本地数据，未接真实后端" in INDEX
    assert 'document.body.dataset.mode = mode.live ? "live" : "prototype";' in INDEX


def test_p0_apps_tdz_root_cause_fixed():
    # 根因:旧存档 connected_apps 非空+disabled_apps 缺失,顶层
    # normalizeWelcome->advCfgOf->APPS.filter 撞 TDZ 杀死主脚本,
    # 几乎所有按钮同弹打开失败。等强重定向:清理版地基在主脚本
    # 之前 migrateAll 归一该种子形状(disabled_apps 补 []),且
    # 逐键 try/catch、归一抛错降级登记,绝不杀主脚本。
    assert 'changed = normArr(st, "disabled_apps", path + ".advancedConfig.skills_tools", bucket, changed);' in INDEX
    assert INDEX.index("migrateAll();") < INDEX.index(
        'const KEY="jarvis-avatar-studio-employees-v1"')
    assert "try { migrateKey(k); } catch (e)" in INDEX
    assert "normalize-error: " in INDEX


def test_p0_top_level_init_never_kills_script():
    # 等强重定向（清理版入口）：旧 normalizeWelcome/applyTheme/
    # cpickEnhanceAll 不存在；现行主脚本顶层 init 逐个 try 包裹，
    # 任一抛错只记 console 不杀后续 init 与按钮绑定。
    for fn in ("migrateIds", "migrateAvatars", "renderNav",
               "renderAll", "setMobile", "liveBoot"):
        assert f'try{{{fn}()' in INDEX or f'try{{{fn}(' in INDEX, fn
    # 每个 init 失败都留痕，不静默吞
    for fn in ("migrateIds", "migrateAvatars", "renderAll", "setMobile"):
        assert f'[init] {fn}' in INDEX, fn


def test_p0_migration_backup_idempotent_no_delete():
    # 等强重定向:现行地基备份后缀/schema 常量同口径,另锁备份
    # 绝不覆盖(首份原文最可信)与标记幂等比对。
    assert 'var BACKUP_SUFFIX = ".pre-migration-20261218";' in INDEX
    assert "var SCHEMA = 2;" in INDEX
    assert "if (lsGet(bk) != null) return;" in INDEX
    assert "if (v._schemaVersion !== SCHEMA) { v._schemaVersion = SCHEMA; changed = true; }" in INDEX
    assert "prev.version !== SCHEMA" in INDEX
    assert "jarvis-preview-clean" not in INDEX  # 清数据方案已撤销


def test_p0_kind_whitelist_preserves_legacy():
    # 等强重定向:现行 KIND 白名单只认已知 kind 走卡片渲染,未知/
    # 旧 kind 落回普通气泡不丢消息。Hermes 移植后 Bot 气泡走
    # mdHTML(转义优先,原始 HTML 不放行),kind 卡与用户气泡仍
    # esc(m.text) 原文保留。
    assert "const KIND={task:" in INDEX
    assert 'approval:["审批请求","kind-approval"]' in INDEX
    # 聊天渲染已迁 React island：kind 白名单经 kindLabels 传入，未知 kind 落气泡
    assert "function msgsHTML" not in INDEX
    assert "kindLabels:KIND" in INDEX
    isl = (ROOT / "frontend/src/workbench/islands.tsx").read_text(encoding="utf-8")
    assert "snap.kindLabels[m.kind]" in isl


def test_p0_button_error_distinguishes_cause():
    assert '_btnErr("切换员工",e)' in INDEX
    assert '_btnErr("打开创建",e)' in INDEX
    assert "function _errLoc(e)" in INDEX
