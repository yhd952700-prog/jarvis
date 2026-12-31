"""深层窗口美化第二批守卫（台账 1/3/11/12/13/19/20/21/22/23，
2026-12-24）。

开机跳过键 44 + 启动屏命名空间登记、手机/桌面创建命名统一
创建员工、连接应用/技能/工具三页统一规格（分类行 aria-pressed、
键高 ctl、选中态底色、空态结构化）、审计日志命名统一与行式空态、
设置深层（主机健康/备份升级通知代码图谱/网络设备记忆/全局权限
策略聊天扩展收件箱）未连接诚实占位行。真实逻辑/审批不变，
三入口保留定版形态不删功能。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
BOOT = (WB / "boot-v5.js").read_text(encoding="utf-8")
MOBILE = (WB / "mobile-island.tsx").read_text(encoding="utf-8")
APPS = (WB / "apps-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
LOG = (WB / "log-viewer.tsx").read_text(encoding="utf-8")
SETTINGS = (WB / "settings-island.tsx").read_text(encoding="utf-8")
ORG = (WB / "org-stage-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_boot_skip_44_and_jm_namespace():
    # 1 跳过键 >=44 + focus-visible + --jb5-* 登记启动屏专用命名空间
    # (boot swapped to v5 2026-12-26, namespace renamed with it)
    assert ".jb5-skip{" in BOOT and "min-height:44px" in BOOT
    assert ".jb5-skip:focus-visible" in BOOT
    assert "--jb5-* 启动屏专用命名空间登记" in BOOT
    assert "不进全局令牌层" in BOOT


def test_mobile_create_naming_unified():
    # 3 手机菜单/顶栏创建命名与桌面统一为创建员工
    assert 'aria-label="创建员工" title="创建员工"' in MOBILE
    assert "创建 Bot" not in MOBILE
    assert 'id="createPlusBtn" aria-label="创建员工"' in INDEX
    assert ".ph-sheet .nav button{min-height:var(--ctl)}" in CSS


def test_apps_skills_tools_unified_spec():
    # 11 分类行 aria-pressed + 搜索空态结构化 + 连接键 ctl 高
    assert 'aria-pressed={snap.cat === c.name}' in APPS
    assert '"没找到这个应用"' in APPS  # deep4: 空态按筛选分文案
    assert ".jc-apps-conn{" in CSS and "min-height:var(--ctl)}" in CSS
    assert ".jc-apps-pills .chip{min-height:var(--ctl)" in CSS
    # 12/13 技能/工具分开页面（Hughes 2026-12-26 去重复页签）+
    # 搜索框规格 + 空态结构化；snap.tab 只分流两页，无页签 chip
    assert 'snap.tab === "skills"' in SKILLS
    assert 'snap.tab === "tools"' in SKILLS
    assert '"chip" + (snap.tab === t[0]' not in SKILLS
    assert 'title="还没有技能"' in SKILLS
    assert 'title="还没有工具"' in SKILLS
    assert ".jc-sk-q{" in CSS and "min-height:var(--ctl)" in CSS
    assert ".jc-card-acts .chip.on{" in CSS
    # 图标单源：应用/技能内置卡同走 IconSvg + jc-apps-ico
    assert "IconSvg" in APPS and "jc-apps-ico" in APPS
    assert "IconSvg" in SKILLS and "jc-apps-ico" in SKILLS


def test_audit_log_naming_and_rows():
    # 19 未定义变量清零（--amber/--line 令牌）、圆角令牌、命名统一审计日志
    assert "var(--accent)" not in LOG and "var(--border)" not in LOG
    assert 'borderRadius: "var(--rd-12)"' in LOG
    assert "borderRadius: 10" not in LOG
    assert '<Line t="审计日志"' in SETTINGS
    assert "查看审计日志" in SETTINGS and "收起审计日志" in SETTINGS
    assert "审计记录" not in SETTINGS
    # 行式空态结构化 + 键高 ctl
    assert 'className="jc-log-empty"' in LOG
    assert ".jc-log-empty{" in CSS
    assert "[data-log-viewer] .set-btn{min-height:var(--ctl)}" in CSS


def test_settings_deep_honest_rows():
    # 20 主机健康/运行概况行式（p35 SetRow + 结构化 note 在位）
    assert 'label="主机健康"' in SETTINGS
    assert '"operations", "运行概况"' in SETTINGS
    assert ".set-wrap .set-btn{min-height:var(--ctl)" in CSS
    # 21/22/23 标题与台账名一致 + 一行说明不重复 + 未连接诚实占位
    assert 'title="备份、升级、通知与代码图谱"' in SETTINGS
    assert 'title="网络设备与记忆"' in SETTINGS
    assert 'title="全局权限策略、聊天扩展与收件箱"' in SETTINGS
    assert SETTINGS.count("<Tag t={COPY.unconnected} />") >= 3  # ci-cz: 文案单源 COPY.unconnected="未连接"
    assert "还没连接后端：备份与升级状态" in SETTINGS
    assert "还没连接后端：设备与记忆状态" in SETTINGS
    assert "还没连接后端：策略与收件箱" in SETTINGS
    # ActionPanel sub 一行说明（live 面），执行仍走原 bridge
    assert "sub?: string" in ORG and 'className="jc-adv-sub"' in ORG
    assert ".jc-adv-sub{" in CSS
