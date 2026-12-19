"""清理版入口功能缺口登记（2026-12-18 全量回归 108 红分诊）。

2.0.2 入口 = ui2-clean 逐字副本（936aaa39）。以下用例钉旧
ui2-workbench 入口的内部标识/单接缝纪律，或对应功能面（插件卡、
推送 UI、设备绑定、跨设备配对、pages35 卡、botconsole 抽屉等）
尚未在清理版重接。断言不删不降：登记为 strict xfail，功能重接
后 XPASS(strict) 会逼删登记行。逐项缺口见
JOURNAL-installer-p0-20261218 全量回归节。
"""

CLEAN_ENTRY_GAP_NODEIDS = frozenset({
    'tests/test_accept2_toast_cards.py::test_app_skill_tool_cards_really_activate',
    'tests/test_botconsole2_h3.py::test_drawer_group_rows_complete',
    'tests/test_botconsole2_h3.py::test_drawer_renders_six_groups_from_advanced_config',
    'tests/test_botconsole2_h3.py::test_drawer_source_honesty',
    'tests/test_botconsole_g1.py::test_console_four_zones_and_controls',
    'tests/test_botconsole_h1.py::test_frontend_computer_and_results_wiring',
    'tests/test_computer_screen_terminal.py::test_frontend_terminal_and_stream_contract',
    'tests/test_connect_apps_catalog_audit.py::test_catalog_matches_backend_truth',
    'tests/test_connect_apps_catalog_audit.py::test_categories_dynamic_and_honest_labels',
    'tests/test_cross_device_claim_ui.py::test_index_claim_ui_wired_single_seam',
    'tests/test_cross_device_final.py::test_index_sync_offline_conflict_wired_single_seam',
    'tests/test_device_binding_ui.py::test_index_binding_ui_wired_single_seam',
    'tests/test_device_binding_xspace.py::test_pair_logic_via_node',
    'tests/test_device_binding_xspace.py::test_xspace_hooks_and_single_seam',
    'tests/test_draft_ui.py::test_index_draft_ui_wired_single_seam',
    'tests/test_frontend_idempotency_20261217.py::test_adapter_idempotency_static_contract',
    'tests/test_mascot13_producers.py::test_ui2_frontend_13states_wiring',
    'tests/test_mascot13b.py::test_frontend_material_supplied_wiring',
    'tests/test_mascot_waiting.py::test_frontend_waiting_section_same_source_desktop_mobile',
    'tests/test_model_hub_oauth_e2e.py::test_frontend_oauth_callback_in_page_contract_static',
    'tests/test_model_hub_oauth_e2e.py::test_frontend_oauth_contract_static',
    'tests/test_pages35_migration.py::test_index_pages35b_card_uses_adapter_only_no_backend_paths',
    'tests/test_pages35_migration.py::test_index_pages35c_card_uses_adapter_only_no_backend_paths',
    'tests/test_pages35_migration.py::test_index_pages35d_card_uses_adapter_only_no_backend_paths',
    'tests/test_pages35_migration.py::test_index_pages35e_operable_card_wiring',
    'tests/test_pages35_migration.py::test_index_pages35f_operable2_card_wiring',
    'tests/test_pages35_migration.py::test_index_small_card_uses_adapter_only_no_backend_paths',
    'tests/test_pages35_migration.py::test_pages35e_actions_behavior_via_node_harness',
    'tests/test_pages35_migration.py::test_pages35f_actions_behavior_via_node_harness',
    'tests/test_secret_space_ui.py::test_index_ownership_ui_wired_single_seam',
    'tests/test_ui2_file_scope_spaces.py::test_file_card_consumes_scope_spaces_entries',
    'tests/test_ui2_file_scope_spaces.py::test_file_card_legacy_fallback_and_honest_errors',
    'tests/test_ui2_file_scope_spaces.py::test_file_card_navigation_preview_download_upload',
    'tests/test_ui2_frontend_space_id.py::test_index_passes_current_space_only',
    'tests/test_ui2_push_subscription.py::test_index_push_ui_wired_single_seam',
    'tests/test_ui2_roster_dual_render.py::test_apps_skills_tools_clear_inactive_side',
    'tests/test_ui2_roster_dual_render.py::test_models_render_only_active_side',
    'tests/test_ui2_roster_dual_render.py::test_render_all_renders_only_active_roster_and_clears_other',
    'tests/test_ui2_roster_dual_render.py::test_switch_side_rerenders_roster_and_clears_models_form',
    'tests/test_ui2_settings_groups_touch.py::test_general_group_content_and_order_preserved',
    'tests/test_ui2_suggest_voice.py::test_voice_listening_state_wave_timer_toggle',
})
