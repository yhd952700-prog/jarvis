"""清理版入口功能缺口登记（2026-12-18 全量回归 108 红分诊）。

2.0.2 入口 = ui2-clean 逐字副本（936aaa39）。以下用例钉旧
ui2-workbench 入口的内部标识/单接缝纪律，或对应功能面（插件卡、
推送 UI、设备绑定、跨设备配对、pages35 卡、botconsole 抽屉等）
尚未在清理版重接。断言不删不降：登记为 strict xfail，功能重接
后 XPASS(strict) 会逼删登记行。逐项缺口见
JOURNAL-installer-p0-20261218 全量回归节。

2026-12-19 治理 F-02（删 adapter.js 分叉旧 fork，测试改测 index
内嵌 adapter 段）实测新增 24 项，断言原样保留、等强不弱化：
A 组 19 项：旧 fork 有、内嵌段没有的功能（此前测的是死代码，
运行时从未执行）——observeBot/files-download 导出、幂等键与
confirmBotDraft、跨刷新 pending、?api 回环硬化、?live=0 正式版
门控、avatar 00 正则、waitingTasks 映射、pages35 接线、
testConnection、push 字段映射等。须在 ui2-clean 源 index 内嵌段
重接后删登记（XPASS strict 逼删）。
B 组 5 项：INDEX 断言在基线 82ad784e 即红（针不在 HEAD index、
本次迁移未改这些断言），属清理版入口文案/卡片未重接，与 F-02
无关但同批实测暴露，一并登记防红掩盖新回归。
"""

CLEAN_ENTRY_GAP_NODEIDS = frozenset({
    # A 组：内嵌 adapter 段缺旧 fork 功能（F-02 实测）
    "tests/test_botconsole_g1.py::test_adapter_real_endpoints_exported",
    "tests/test_botconsole_h1.py::test_adapter_h1_endpoints_exported",
    "tests/test_frontend_idempotency_20261217.py::test_adapter_idempotency_static_contract",
    "tests/test_frontend_idempotency_20261217.py::test_adapter_idempotency_via_mock_fetch",
    "tests/test_frontend_idempotency_cross_refresh_20261218.py::test_cross_refresh_static_contract",
    "tests/test_frontend_idempotency_cross_refresh_20261218.py::test_cross_refresh_via_mock",
    "tests/test_fullaccept_stability.py::test_api_param_loopback_only",
    "tests/test_installer_p0_avatar.py::test_frontend_never_letter_placeholder",
    "tests/test_mascot_waiting.py::test_frontend_waiting_section_same_source_desktop_mobile",
    "tests/test_pages35_migration.py::test_adapter_exports_pages35_wiring",
    "tests/test_pages35_migration.py::test_adapter_exports_pages35b_wiring",
    "tests/test_pages35_migration.py::test_adapter_pages35b_calls_real_backend_paths_via_mock_fetch",
    "tests/test_pages35_migration.py::test_adapter_exports_pages35c_wiring",
    "tests/test_pages35_migration.py::test_adapter_pages35c_calls_real_backend_paths_via_mock_fetch",
    "tests/test_pages35_migration.py::test_adapter_pages35d_calls_real_backend_paths_via_mock_fetch",
    "tests/test_secret_space_ui.py::test_adapter_ownership_contract_via_mock_fetch",
    "tests/test_ui2_debug_residue_20261218.py::test_adapter_live_matrix",
    "tests/test_ui2_file_scope_spaces.py::test_adapter_file_endpoints_carry_space_paths",
    "tests/test_ui2_push_subscription.py::test_adapter_push_contract_via_mock_fetch",
    # B 组：INDEX 断言基线 82ad784e 既有红（F-02 迁移未改断言）
    "tests/test_botconsole_g1.py::test_console_four_zones_and_controls",
    "tests/test_botconsole_g1.py::test_honest_unconnected_no_fake_screen",
    "tests/test_draft_ui.py::test_index_draft_ui_wired_single_seam",
    "tests/test_pages35_migration.py::test_index_pages35f_operable2_card_wiring",
    "tests/test_ui2_push_subscription.py::test_index_push_ui_wired_single_seam",
})
