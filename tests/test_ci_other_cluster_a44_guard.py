"""ci-other-cluster-a44 guard (CI 52942131630 FAILED303).

- vault_bypass duplicate-inflight: a uuid4 whose digit run
  Luhn-reads as a bank card was refused by vault_id, so the
  claimed-approval reply carried approval_request_id=None.
  Bare identifier shapes delegate to the ci50 profile authority.
- logging_rotation desktop shell: a logger left disabled by a
  prior dictConfig stayed silent after _configure_logging.
- local_tool directive goal: sum(range(1, 11)) is 55, not 56
  (pinned in test_local_tool_execution itself).
"""
import logging

from src.common.vault_value import vault_id

# The exact CI request id that read as a bank card.
CI_UUID = "ed145c9f-f2b2-458f-975b-fd08f0540def"


def test_vault_id_keeps_bank_card_shaped_uuid():
    assert vault_id(CI_UUID) == CI_UUID
    # Labelled values still refuse: exemption is bare-shape only.
    assert vault_id("bank-card-6222021234567890") == ""


def test_desktop_configure_logging_reenables_disabled_logger(
        tmp_path, monkeypatch):
    from src.desktop import app as desktop_app

    monkeypatch.setattr(desktop_app, "LOG_DIR", tmp_path)
    pkg_logger = logging.getLogger("src.desktop")
    had_handlers = list(pkg_logger.handlers)
    had_disabled = pkg_logger.disabled
    pkg_logger.handlers.clear()
    pkg_logger.disabled = True
    try:
        desktop_app._configure_logging()
        pkg_logger.info("gateway log at somewhere")
        for handler in pkg_logger.handlers:
            handler.flush()
        text = (tmp_path / "desktop.log").read_text(encoding="utf-8")
    finally:
        for handler in pkg_logger.handlers:
            handler.close()
        pkg_logger.handlers[:] = had_handlers
        pkg_logger.disabled = had_disabled
    assert "gateway log at" in text
