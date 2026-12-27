"""Chat auto-reply by Hughes's rules only (2026-12-26).

Inbound external chat: match a rule -> send exactly that reply;
no match -> hold for Hughes, send nothing; paused -> send nothing.
Every inbound, outbound and hold is logged visibly for Hughes.
No account is claimed connected here; a token is filled by Hughes.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from src.common.atomic_write import atomic_write_text, read_text_with_retry
from src.common.chat_connect_value import (
    MAX_LOG, clean_log_entry, clean_rules, evaluate_reply)
from src.common.data_paths import resolve_store_path
from src.common.engines import data_dir

REPLY_FILE_ENV = "JARVIS_CHAT_REPLY_FILE"
_DEFAULT_PATH = data_dir() / "chat_reply_rules.json"


def _path(path: Optional[Path] = None) -> Path:
    if path:
        return Path(path)
    return Path(resolve_store_path(
        "chat_reply_rules.json", _DEFAULT_PATH, env_var=REPLY_FILE_ENV))


def load_state(path: Optional[Path] = None) -> Dict[str, Any]:
    try:
        payload = json.loads(read_text_with_retry(_path(path)))
    except (FileNotFoundError, OSError, ValueError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    log = payload.get("log")
    entries = []
    if isinstance(log, list):
        for item in log[-MAX_LOG:]:
            entry = clean_log_entry(item)
            if entry is not None:
                entries.append(entry)
    return {"paused": payload.get("paused") is True,
            "rules": clean_rules(payload.get("rules")), "log": entries}


def save_state(state: Dict[str, Any], path: Optional[Path] = None) -> Path:
    target = _path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    clean = {"paused": state.get("paused") is True,
             "rules": clean_rules(state.get("rules")),
             "log": [e for e in (clean_log_entry(x)
                                 for x in state.get("log", [])[-MAX_LOG:])
                     if e is not None]}
    atomic_write_text(target, json.dumps(clean, ensure_ascii=False, indent=2))
    return target


def set_paused(paused: bool, path: Optional[Path] = None) -> Dict[str, Any]:
    state = load_state(path)
    state["paused"] = paused is True
    save_state(state, path)
    return state


def handle_external(message: Any, replier: Optional[Callable[[str], Any]],
                    path: Optional[Path] = None) -> Dict[str, Any]:
    state = load_state(path)
    action, reply = evaluate_reply(message.text, state["rules"],
                                   state["paused"])
    outbound = ""
    if action == "reply" and replier is not None:
        replier(reply)
        outbound = reply
    elif action == "reply":
        action = "hold"
    state["log"].append({
        "channel": str(getattr(message, "channel", "")),
        "sender": str(getattr(message, "sender_label", "")),
        "inbound": message.text if isinstance(message.text, str) else "",
        "action": action, "outbound": outbound})
    save_state(state, path)
    return {"chat_reply": action, "outbound": outbound}
