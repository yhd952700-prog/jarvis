"""Chat-check-f guards: separator-split secret labels, shadow
role/status, encoded/ADS attachments, namespace identities,
PUA/line-separator content."""


def test_separator_split_secret_never_label_or_key():
    from src.common.chat_value import (
        chat_client_request_id_or_none, chat_label_or_none,
        stored_shared_title)
    tok = "A" * 24
    for bad in (f"s.k-{tok}", f"s@k-{tok}", f"sk_-{tok}",
                f"ghp/.{tok}", f"s.k-{tok} notes"):
        assert chat_label_or_none(bad, 200) is None, bad
        assert chat_client_request_id_or_none(bad) is None, bad
        assert stored_shared_title(bad) == "", bad
    assert chat_label_or_none("docs/guide: intro", 200)
    assert chat_label_or_none("100% coverage", 200)
    assert chat_label_or_none("café 讨论", 200)


def test_shadow_role_status_read_true_value():
    from src.common.chat_value import (
        chat_role_or_none, chat_status_or_none, stored_status)
    assert chat_role_or_none("ｕｓｅｒ") == "user"
    assert chat_role_or_none("assistant\u200b") == "assistant"
    assert chat_status_or_none("ｅｒｒｏｒ") == "error"
    assert stored_status("ｅｒｒｏｒ") == "error"
    assert chat_role_or_none("ｓｙｓｔｅｍ") is None
    assert chat_status_or_none("ｄｏｎｅ") is None


def test_attachment_encoded_ads_case_shadow():
    from src.common.chat_value import (
        chat_attachments_or_none, stored_attachments)
    for bad in ("%2e%2e/secret.txt", "a%2fb.txt", "x:ads",
                "dir./a.txt", "\ue000a.txt", "a.txt."):
        assert chat_attachments_or_none([{"path": bad}]) is None, bad
    assert chat_attachments_or_none(
        [{"path": "a.txt"}, {"path": "A.TXT"}]) is None
    assert chat_attachments_or_none(
        [{"path": "a.txt", "name": "b.txt."}]) is None
    assert stored_attachments(
        '[{"path":"%2e%2e/x.txt"},{"path":"ok.txt"}]'
    ) == [{"path": "ok.txt"}]
    assert chat_attachments_or_none(
        [{"path": "café/中文.txt", "name": "中文.txt"}])


def test_namespace_ads_encoded_identities_refused():
    from src.common.chat_value import (
        chat_principal_or_none, shared_bot_name_or_none,
        shared_owner_or_none, shared_thread_id_or_none)
    for bad in ("agent:alice", "agent.alice", "bot:alice",
                "alice:ads", "alice::$DATA"):
        assert chat_principal_or_none(bad) is None, bad
        assert shared_bot_name_or_none(bad) is None, bad
        assert shared_owner_or_none(bad) is None, bad
    for bad in ("alice%3aads", "../alice", "\ue000alice", "CON"):
        assert shared_bot_name_or_none(bad) is None, bad
        assert shared_owner_or_none(bad) is None, bad
    assert shared_thread_id_or_none("agent:alice") is None
    assert shared_thread_id_or_none("alice:ads") is None
    assert chat_principal_or_none("llama3:8b") == "llama3:8b"
    assert chat_principal_or_none("café") == "café"
    assert shared_bot_name_or_none("贾维斯") == "贾维斯"
    assert shared_thread_id_or_none("shared-abc") == "shared-abc"


def test_content_pua_line_separator_refused_and_dropped():
    from src.common.chat_value import (
        chat_content_or_none, chat_label_or_none, stored_content)
    for bad in ("hi\ue000there", "a\u2028b", "a\u2029b",
                "a\u034fb"):
        assert chat_content_or_none(bad) is None, repr(bad)
    assert stored_content("hi\ue000\u2028x") == "hix"
    assert chat_label_or_none("\ue000abc", 200) is None
    assert chat_content_or_none("café 中文 ❤️") is not None
