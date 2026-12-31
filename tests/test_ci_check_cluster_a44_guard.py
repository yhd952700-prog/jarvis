"""check a44 guard: text/list length-bound garbage reads garbage form.

The bound on these faces is only touched when the text is valid, so
garbage bounds (str/None/list/dict/bool/float/NaN/inf) crashed with
TypeError on valid text. Bound is judged exact-int first (sandbox
text_or_empty high=None stays legal unbounded); garbage bound reads
each face's existing garbage form.
"""
import importlib
import math

# (module, function, bound param, garbage-form source)
FACES = [
    ('action_value', 'clean_text', 'high', '""'),
    ('action_value', 'optional_text_or_none', 'high', 'None'),
    ('action_value', 'text_or_none', 'high', 'None'),
    ('anchor_value', 'signature_text_or_none', 'cap', 'None'),
    ('anchor_value', 'token_text_or_none', 'cap', 'None'),
    ('approval_value', 'exact_token_or_empty', 'cap', '""'),
    ('asana_value', 'asana_text_value', 'limit', '""'),
    ('audit_value', 'audit_principal_or_none', 'cap', 'None'),
    ('audit_value', 'optional_text_or_none', 'cap', '(False, None)'),
    ('audit_value', 'optional_token_or_none', 'cap', '(False, None)'),
    ('audit_value', 'text_or_none', 'cap', 'None'),
    ('audit_value', 'token_or_none', 'cap', 'None'),
    ('automation_value', 'clean_label', 'high', '""'),
    ('automation_value', 'preview_or_none', 'high', 'None'),
    ('cli_value', 'argv_text_or_none', 'max_len', 'None'),
    ('computer_value', 'label_or_empty', 'high', '""'),
    ('computer_value', 'text_or_none', 'high', 'None'),
    ('content_value', 'content_text_or_empty', 'limit', '""'),
    ('crm_value', 'crm_text_value', 'limit', '""'),
    ('dashboard_value', 'text_or_none', 'cap', 'None'),
    ('dashboard_value', 'token_or_none', 'cap', 'None'),
    ('desktop_value', 'judged_desktop_text', 'limit', 'None'),
    ('diagnostics_value', 'judged_text', 'limit', 'None'),
    ('discord_value', 'discord_name_value', 'limit', '""'),
    ('discord_value', 'discord_text_value', 'limit', '""'),
    ('distill_value', 'exact_text', 'max_len', 'None'),
    ('distill_value', 'exam_text_or_none', 'max_len', 'None'),
    ('eval_value', 'eval_text', 'cap', 'None'),
    ('evaluator_value', 'judged_text', 'limit', 'None'),
    ('executor_value', 'bounded_text_or_empty', 'cap', '""'),
    ('exit_value', 'exit_text_or_empty', 'limit', '""'),
    ('failure_value', 'failure_multiline_text_or_empty', 'limit', '""'),
    ('failure_value', 'failure_text_or_empty', 'limit', '""'),
    ('feed_value', 'feed_display_text', 'limit', '""'),
    ('gateway_value', 'console_text', 'limit', 'None'),
    ('google_value', 'gw_text_value', 'limit', '""'),
    ('heartbeat_value', 'heartbeat_text', 'limit', '""'),
    ('history_value', 'history_text_or_none', 'cap', 'None'),
    ('inbox_value', 'inbox_label_or_empty', 'limit', '""'),
    ('inbox_value', 'inbox_text_or_empty', 'limit', '""'),
    ('installer_value', 'exact_text', 'limit', 'None'),
    ('integration_value', 'log_line_text', 'limit', '""'),
    ('log_value', 'judged_formatter_text_or_none', 'maximum', 'False'),
    ('mail_value', 'mail_text_value', 'limit', '""'),
    ('manifest_value', 'clean_text', 'max_len', 'None'),
    ('market_value', 'share_text', 'limit', 'None'),
    ('navigation_value', 'exact_text_or_empty', 'max_chars', '""'),
    ('notion_value', 'ntn_text_value', 'limit', '""'),
    ('open_value', 'judged_text', 'max_chars', '""'),
    ('packaging_value', 'exact_text', 'limit', 'None'),
    ('preview_value', 'label_or_empty', 'max_chars', '""'),
    ('preview_value', 'secret_input_or_empty', 'max_chars', '""'),
    ('roster_value', 'judged_text', 'limit', 'None'),
    ('roster_value', 'text_or_empty', 'limit', '""'),
    ('rss_value', 'rss_display_text', 'limit', '""'),
    ('rss_value', 'rss_text_or_none', 'max_len', 'None'),
    ('sandbox_value', 'str_list', 'max_items', '[]'),
    ('sandbox_value', 'str_list', 'max_len', '[]'),
    ('sandbox_value', 'text_or_empty', 'high', '""'),
    ('security_evidence_value', 'field_or_empty', 'max_len', '""'),
    ('selfmod_value', 'clean_text', 'high', '""'),
    ('selfmod_value', 'finding_text', 'high', '""'),
    ('shell_value', 'cwd_roots_or_none', 'max_items', 'None'),
    ('shell_value', 'optional_token_or_none', 'max_chars', 'None'),
    ('shell_value', 'string_list_or_none', 'max_items', 'None'),
    ('shell_value', 'string_list_or_none', 'max_chars', 'None'),
    ('shell_value', 'token_or_none', 'max_chars', 'None'),
    ('show_value', 'display_block', 'max_chars', '""'),
    ('show_value', 'display_text', 'max_chars', '""'),
    ('show_value', 'html_text', 'max_chars', '""'),
    ('slack_value', 'slk_text_value', 'limit', '""'),
    ('spend_value', 'spend_id_or_none', 'max_chars', 'None'),
    ('spend_value', 'spend_text_or_none', 'max_chars', 'None'),
    ('startup_value', 'clean_text', 'max_len', 'None'),
    ('team_value', 'team_text', 'limit', '""'),
    ('telemetry_value', 'judged_env_text', 'max_len', 'None'),
    ('template_value', 'judged_template', 'max_chars', 'None'),
    ('threshold_value', 'threshold_text_or_none', 'limit', 'None'),
    ('throttle_value', 'judged_text', 'max_len', 'None'),
    ('ticket_value', 'ticket_text_or_none', 'limit', 'None'),
    ('upgrade_value', 'judged_bounded_text', 'cap', '""'),
    ('upgrade_value', 'judged_optional_bounded_text', 'cap', 'None'),
    ('verification_value', 'judged_label', 'high', 'None'),
    ('web_value', 'web_text_or_none', 'max_chars', 'None'),
    ('windows_value', 'text_or_empty', 'high', '""'),
    ('worldmodel_value', 'name_or_none', 'cap', 'None'),
]

GARBAGE_BOUNDS = ["false", None, [], {}, True, 1.5, math.nan, math.inf]


def _face(mod, fn):
    return getattr(importlib.import_module("src.common." + mod), fn)


def test_garbage_bound_reads_garbage_form():
    assert len(FACES) >= 86
    for mod, fn, bound, garbage_form in FACES:
        face = _face(mod, fn)
        expected = eval(garbage_form)  # noqa: S307 - literal from table
        for garbage in GARBAGE_BOUNDS:
            if mod == "sandbox_value" and fn == "text_or_empty" \
                    and garbage is None:
                continue  # high=None is legal unbounded
            result = face("x", **{bound: garbage})
            assert result == expected, (mod, fn, bound, garbage, result)


def test_valid_text_and_default_bound_unchanged():
    for mod, fn, bound, _ in FACES:
        face = _face(mod, fn)
        face("x")  # default bound: no crash
        face("x", **{bound: 100000})  # generous exact-int bound: no crash


def test_exact_int_bound_still_bounds():
    from src.common.action_value import clean_text, text_or_none
    assert clean_text("abcdef", high=3) == "abc"
    assert text_or_none("abcdef", high=3) is None
    assert text_or_none("ab", high=3) == "ab"
