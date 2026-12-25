"""存量权威16界面入口守卫（2026-12-24 B片）。

16项在工作页任务内页「技术工具」卡逐项登记：已有真入口的
（灾备状态/全文搜索/向量搜索/国际化/服务器监控）登记指路
不重复造；缺入口的补真按钮经既有唯一权威网关面；无网关
执行面的只核 tech-cluster overview 登记或如实登记，不假装
执行。演练类危险色+确认；未连接诚实空态无假数据；不新增
一级入口；未建4无按钮口径不变。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

SECTIONS = (
    "性能调优（缓存与 CI 预算门，无界面调参）",
    "灾备演练（备份恢复演练，异地未配置不上传）",
    "离线同步（CRDT 同步权威，离线壳由 Service Worker 登记）",
    "插件沙箱（插件清单只读，沙箱执行在后端）",
    "链路追踪（OTel 追踪状态，只读）",
    "混沌测试（隔离临时目录演练，不碰真数据）",
    "数据迁移（Alembic 迁移注册表，迁移不经页面执行）",
    "消息队列（事件总线与 outbox，队列不经页面投递）",
    "全文搜索（已有入口：顶栏全局搜索）",
    "向量搜索（已有入口：顶栏全局搜索）",
    "断点恢复（任务 checkpoint 与 journal 水位）",
    "热更新（签名更新器与通道，正式包门不绕）",
    "国际化（已有入口：设置→语言）",
    "代码审查（代码图谱状态，只读）",
    "自动测试（CI 与本地测试套件，无界面执行面）",
    "服务器监控（已有入口：设置→系统状态）",
)

RETAINED_KEYS = (
    "performance_tuning", "offline_sync", "data_migration",
    "message_queue", "checkpoint_resume",
)


def test_sixteen_sections_mounted_no_new_top_entry():
    for label in SECTIONS:
        assert label in HTML, label
    assert "技术工具（存量权威，当前空间）" in HTML
    assert "frag.appendChild(stock16Body())" in HTML
    # 安全工具之后挂载，任务内页
    assert HTML.index("securityBody())") < HTML.index("stock16Body())")
    for menu in ('"工作"', '"组织架构"', '"连接模型"', '"设置"'):
        assert menu in HTML, menu


def test_adapter_calls_match_gateway_contract():
    for call in (
            "A.techOverview(sp)",
            "A.opsBackupDrill()",
            "A.listPlugins()",
            "A.opsTracing()",
            "A.opsChaosDrill()",
            "A.opsChaosLast()",
            "A.opsUpgradeStatus()",
            "A.opsUpgradeCheck()",
            "A.codeGraphStatus(sp)",
            'request("/v1/code-graph/status" + spaceIdQs(spaceId))',
            'request("/v1/ops/chaos-drill/last")',
            "codeGraphStatus: codeGraphStatus",
            "opsChaosLast: opsChaosLast",
    ):
        assert call in HTML, call
    for key in RETAINED_KEYS:
        assert f'wkBtn("stock16-retained","核登记","{key}")' in HTML, key
    # overview retained 响应键按契约读
    assert "d.retained" in HTML and "hit.authority" in HTML


def test_existing_entries_registered_not_duplicated():
    for note in ("备份状态已有入口：设置→备份",
                 "知识混合检索（向量+关键词）已在全局搜索接通",
                 "英文词典已接通，第二语言待触发",
                 "健康与指标已在设置系统状态接通"):
        assert note in HTML, note


def test_honest_no_fake_execution():
    assert "还没连接后端，下面是入口登记面，未读取、不显示假数据。" in HTML
    assert 'f16Run("stock16"' in HTML
    for note in ("不假装调参", "页面不假装执行",
                 "迁移不经页面执行", "队列不经页面投递",
                 "不绕正式包门", "overview 未登记此项"):
        assert note in HTML, note


def test_danger_drills_color_and_confirm():
    assert 'stock16DangerBtn("stock16-dr-drill","跑恢复演练")' in HTML
    assert 'stock16DangerBtn("stock16-chaos-run","跑混沌演练")' in HTML
    assert 'confirm("跑一次备份恢复演练？' in HTML
    assert 'confirm("跑一次混沌演练？' in HTML


def test_touch_target_token_44():
    assert "--ctl:44px" in HTML
    assert "min-height:var(--ctl)" in HTML
