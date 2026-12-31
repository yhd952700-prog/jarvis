"""Desktop verdict/input shape judgement sole authority
(desktop-check-b/c 2026-12-27).

Residual desktop surfaces took tampered shapes straight
through: the window-icon / stop-log / no-window-flags
adapters consumed TS verdicts unjudged (index -1 wrapped to
the last icon candidate, 999 crashed, a fake ``uri`` verdict
minted ``data:image/png;base64,None``, a fake apply ``true``
reported icon success, container graceful crashed the stop
line, append ``true`` on OSError faked a written log, and
``probe_flag`` on POSIX / a container CREATE_NO_WINDOW rode
out as creationflags); stop-log inputs rode raw (container
source repr with secrets into the log, newline source forged
log lines, ``graceful="false"`` read True, bool/negative/
float pid, inf/nan ``at`` crashed); and the diagnostics-dir
env override rode raw (newline/control/relative/unbounded).
Judgement here only accepts the exact verdict the TS core
would emit for the staged facts, exact input shapes, and a
bounded absolute env dir; garbage fails closed, nothing
echoes. Probe/shortcut/icon/tray/stop judged surfaces and
the TS cores are not redone.
"""
from __future__ import annotations
from src.common.policy_value import finite_number_or_none

import re
from pathlib import Path
from typing import Any, Optional
from src.common.policy_value import int_in_range_or_none

_SOURCE_RE = re.compile(r"[A-Za-z0-9_.\-]{1,64}")
_PID_MAX = 999_999_999
_AT_MAX = 4_102_444_800.0  # 2100-01-01 UTC
_FLAG_MAX = 0xFFFF_FFFF
_DIR_MAX = 1024


def _exact_verdict(verdict: Any, expected: Optional[dict]) -> Optional[dict]:
    if expected is None or type(verdict) is not dict:
        return None
    if set(verdict) != set(expected):
        return None
    for key, want in expected.items():
        got = verdict[key]
        if type(got) is not type(want) or got != want:
            return None
    return dict(expected)


def _stage(facts: Any) -> Optional[str]:
    if type(facts) is not dict:
        return None
    stage = facts.get("error_stage")
    if type(stage) is str and stage:
        return stage
    return None


def window_icon_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS window-icon verdict for the staged facts."""
    if type(facts) is not dict or type(op) is not str:
        return None
    stage = _stage(facts)
    if stage is not None:
        expected = {"action": "raise_probe", "stage": stage} \
            if has_exc else None
        return _exact_verdict(verdict, expected)
    if op in ("icon", "png"):
        hits = facts.get("hits")
        if type(hits) is not list or any(type(h) is not bool for h in hits):
            return None
        index = next((i for i, h in enumerate(hits) if h), -1)
        expected = {"action": "path", "index": index} if index >= 0 \
            else {"action": "none"}
    elif op == "data_uri":
        if facts.get("present") is not True:
            expected = {"action": "empty"}
        elif facts.get("outcome") == "oserror":
            expected = {"action": "warn_empty"} if has_exc else None
        elif facts.get("outcome") == "ok":
            expected = {"action": "uri"}
        else:
            expected = None
    elif op == "apply":
        if (facts.get("icon_present") is True
                and facts.get("icon_outcome") == "ok") or (
                facts.get("png_present") is True
                and facts.get("png_outcome") == "ok"):
            expected = {"action": "true"}
        elif facts.get("png_present") is True \
                and facts.get("png_outcome") == "exception":
            expected = {"action": "warn_false"} if has_exc else None
        else:
            expected = {"action": "false"}
    else:
        return None
    return _exact_verdict(verdict, expected)


def stop_log_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS stop-log verdict for the staged facts."""
    if type(facts) is not dict or type(op) is not str:
        return None
    stage = _stage(facts)
    if stage is not None:
        expected = {"action": "raise_probe", "stage": stage} \
            if has_exc else None
        return _exact_verdict(verdict, expected)
    if op == "describe":
        def label(state: Any) -> str:
            return "True" if state == "true" else \
                "False" if state == "false" else "unknown"

        expected = {
            "action": "line",
            "source": "value" if facts.get("source_present") is True
            else "unknown",
            "pid": "value" if facts.get("pid_present") is True
            else "unknown",
            "graceful": label(facts.get("graceful_state")),
            "forced": label(facts.get("forced_state")),
        }
    elif op == "append":
        if facts.get("outcome") == "oserror":
            expected = {"action": "false"}
        elif facts.get("outcome") == "ok":
            expected = {"action": "true"}
        else:
            expected = None
    else:
        return None
    return _exact_verdict(verdict, expected)


def platform_verdict_or_none(
    verdict: Any, op: str, facts: Any, *, has_exc: bool,
) -> Optional[dict]:
    """Exact TS no-window-flags verdict for the staged facts."""
    if type(facts) is not dict or type(op) is not str:
        return None
    if op == "platform":
        if facts.get("outcome") == "error":
            stage = _stage(facts)
            expected = {"action": "raise_probe", "stage": stage} \
                if stage is not None and has_exc else None
        elif facts.get("is_nt") is True:
            expected = {"action": "probe_flag"}
        elif facts.get("is_nt") is False:
            expected = {"action": "return_zero"}
        else:
            expected = None
    elif op == "flag":
        if facts.get("outcome") == "flag":
            expected = {"action": "return_flag"}
        elif facts.get("outcome") == "error":
            stage = _stage(facts)
            expected = {"action": "raise_probe", "stage": stage} \
                if stage is not None and has_exc else None
        else:
            expected = None
    else:
        return None
    return _exact_verdict(verdict, expected)


def judged_creation_flag(value: Any) -> Optional[int]:
    """Exact bounded creationflags int; garbage reads None."""
    return int_in_range_or_none(value, 0, _FLAG_MAX)


def judged_stop_source(value: Any) -> Optional[str]:
    """Single-token bounded stop source; garbage reads None."""
    if type(value) is str and _SOURCE_RE.fullmatch(value):
        return value
    return None


def judged_caller_pid(value: Any) -> Optional[int]:
    """Exact pid (legacy digit string kept); garbage None."""
    if type(value) is int and 1 <= value <= _PID_MAX:
        return value
    if type(value) is str and value.isascii() and value.isdigit() \
            and len(value) <= 9:
        pid = int(value)
        if 1 <= pid <= _PID_MAX:
            return pid
    return None


def judged_stop_flag_state(value: Any) -> str:
    """Tri-state flag: exact bool / legacy int 0-1 only."""
    if value is None:
        return "none"
    if value is True or (type(value) is int and value == 1):
        return "true"
    if value is False or (type(value) is int and value == 0):
        return "false"
    return "none"


def judged_stop_at(value: Any) -> Optional[float]:
    """Exact finite bounded epoch; garbage reads None."""
    number = finite_number_or_none(value)
    if number is not None and 0 <= number <= _AT_MAX:
        return number
    return None


def judged_env_dir(value: Any) -> Optional[Path]:
    """Bounded absolute env dir (``~`` expanded); garbage None."""
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > _DIR_MAX:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in text):
        return None
    path = Path(text).expanduser()
    if not path.is_absolute():
        return None
    return path


# --- desktop-check-c: firewall/about verdicts + shapes ---

def _deep_exact(got: Any, want: Any) -> bool:
    if type(got) is not type(want):
        return False
    if type(want) is list:
        return len(got) == len(want) and all(
            _deep_exact(g, w) for g, w in zip(got, want))
    if type(want) is dict:
        return set(got) == set(want) and all(
            _deep_exact(got[k], want[k]) for k in want)
    return got == want


def _exact2(verdict: Any, expected: Optional[dict]) -> Optional[dict]:
    if expected is None or type(verdict) is not dict:
        return None
    return dict(expected) if _deep_exact(verdict, expected) else None


def _sb(facts: dict, name: str) -> Any:
    value = facts.get(name)
    return value if value is None or type(value) is bool else "bad"


def _rb(facts: dict, name: str) -> Any:
    value = _sb(facts, name)
    return value if type(value) is bool else "bad"


def _firewall_expected(method: str, f: dict) -> Optional[dict]:
    if method == "run_result":
        is_nt, outcome = _rb(f, "is_nt"), f.get("run_outcome")
        rz, st = _sb(f, "returncode_zero"), _sb(f, "stderr_truthy")
        if "bad" in (is_nt, rz, st) or outcome not in (
                "not_run", "error", "ok"):
            return None
        if not is_nt:
            return {"pick": "non_windows"} if outcome == "not_run" \
                and rz is None and st is None else None
        if outcome == "error":
            return {"pick": "exception"} if rz is None \
                and st is None else None
        if outcome != "ok" or rz is None:
            return None
        if rz:
            return {"pick": "stdout"} if st is None else None
        return {"pick": "stderr" if st else "exit_code"} \
            if st is not None else None
    if method == "parse_list":
        tt, outcome = _rb(f, "text_truthy"), f.get("parse_outcome")
        isd, isl = _sb(f, "value_is_dict"), _sb(f, "value_is_list")
        items = f.get("item_is_dict")
        if "bad" in (tt, isd, isl) or outcome not in (
                "not_parsed", "decode_error", "value"):
            return None
        if not tt:
            return {"pick": "empty", "keep_indices": []} \
                if outcome == "not_parsed" and isd is None \
                and isl is None and items is None else None
        if outcome == "decode_error":
            return {"pick": "decode_error", "keep_indices": []} \
                if isd is None and isl is None and items is None \
                else None
        if outcome != "value" or isd is None or isl is None \
                or (isd and isl):
            return None
        if not isd and not isl:
            return {"pick": "not_list", "keep_indices": []} \
                if items is None else None
        if type(items) is not list or any(
                type(v) is not bool for v in items):
            return None
        if isd and items != [True]:
            return None
        return {"pick": "items", "keep_indices": [
            i for i, v in enumerate(items) if v]}
    if method == "allow_rule":
        out, eq = _rb(f, "out_is_none"), _sb(f, "normalized_eq_true")
        if "bad" in (out, eq):
            return None
        if out:
            return {"found": None} if eq is None else None
        return {"found": eq} if eq is not None else None
    if method == "truthy":
        is_t = _rb(f, "is_true")
        eq, ss = _sb(f, "eq_one_truthy"), _sb(f, "str_in_set")
        if "bad" in (is_t, eq, ss):
            return None
        if is_t:
            return {"truthy": True, "pick": "is_true"} \
                if eq is None and ss is None else None
        if eq is None:
            return None
        if eq:
            return {"truthy": True, "pick": "eq_one"} \
                if ss is None else None
        return {"truthy": ss, "pick": "str_set"} \
            if ss is not None else None
    if method == "network_category":
        is_s, st = _rb(f, "value_is_str"), _sb(f, "str_truthy")
        eq = [_sb(f, f"eq_{i}") for i in range(3)]
        if "bad" in [is_s, st, *eq]:
            return None
        if is_s and st:
            return {"pick": "value"} \
                if all(v is None for v in eq) else None
        if is_s and st is None or not is_s and st is not None:
            return None
        if any(v is None for v in eq) or sum(eq) > 1:
            return None
        for name, hit in zip(("public", "private", "domain"), eq):
            if hit:
                return {"pick": name}
        return {"pick": "str_value"}
    if method == "inspect":
        keys = ("is_nt", "profiles_error", "networks_error",
                "enabled_any", "public_any", "port_truthy")
        vals = {k: _rb(f, k) for k in keys}
        le = _sb(f, "listeners_error")
        la = _sb(f, "listeners_any")
        sub = _sb(f, "addresses_subset_loopback")
        ae = _sb(f, "allow_error")
        state = f.get("allow_state")
        if "bad" in [*vals.values(), le, la, sub, ae]:
            return None
        port = vals["port_truthy"]
        if not port:
            if any(v is not None for v in (le, la, sub, ae)) \
                    or state is not None:
                return None
        else:
            if le is None or la is None or ae is None or state \
                    not in ("none", "false", "true"):
                return None
            if not la and sub is not None:
                return None
            if la and sub is None:
                return None
        errors = []
        if vals["profiles_error"]:
            errors.append("profiles")
        if vals["networks_error"]:
            errors.append("networks")
        if port and le:
            errors.append("listeners")
        if port and ae:
            errors.append("allow_rule")
        reasons, risk = [], "low"
        if port and not la:
            risk = "high"
            reasons.append("no_listener")
        elif port and la:
            if sub:
                risk = "high"
                reasons.append("loopback_only")
            else:
                reasons.append("listening")
        if vals["public_any"]:
            risk = "high"
            reasons.append("public_network")
        if vals["enabled_any"] and port and state == "false" \
                and risk != "high":
            risk = "medium"
            reasons.append("no_allow_rule")
        if vals["enabled_any"] and port and state == "true":
            reasons.append("allow_rule_found")
        return {"supported": vals["is_nt"], "risk": risk,
                "reason_codes": reasons, "error_codes": errors,
                "guidance_pick": "port" if port else "fallback",
                "auto_modify": False}
    return None


def firewall_verdict_or_none(
        verdict: Any, method: str, facts: Any) -> Optional[dict]:
    """Exact TS firewall verdict for the staged facts."""
    if type(facts) is not dict or type(method) is not str:
        return None
    return _exact2(verdict, _firewall_expected(method, facts))


def _about_expected(method: str, f: dict) -> Optional[dict]:
    if method == "package_version":
        found = _rb(f, "metadata_found")
        isf, match = _sb(f, "pyproject_is_file"), _sb(f, "match_found")
        if "bad" in (found, isf, match):
            return None
        if found:
            return {"source": "metadata"} \
                if isf is None and match is None else None
        if isf is None:
            return None
        if not isf:
            return {"source": "none"} if match is None else None
        return {"source": "pyproject" if match else "none"} \
            if match is not None else None
    if method == "git_cache":
        cached, age = _rb(f, "cached"), _sb(f, "age_lt_ttl")
        if "bad" in (cached, age):
            return None
        if not cached:
            return {"action": "probe"} if age is None else None
        return {"action": "hit" if age else "probe"} \
            if age is not None else None
    if method == "git_parse":
        exists, outcome = _rb(f, "git_exists"), f.get("run_outcome")
        vt = _sb(f, "value_truthy")
        p0 = _sb(f, "part0_truthy")
        p1p, p1t = _sb(f, "part1_present"), _sb(f, "part1_truthy")
        none = {"commit_pick": "none", "commit_time_pick": "none"}
        if "bad" in (exists, vt, p0, p1p, p1t) or outcome not in (
                "not_run", "error", "ok"):
            return None
        if not exists:
            return none if outcome == "not_run" and all(
                v is None for v in (vt, p0, p1p, p1t)) else None
        if outcome == "error":
            return none if all(
                v is None for v in (vt, p0, p1p, p1t)) else None
        if outcome != "ok" or vt is None:
            return None
        if not vt:
            return none if all(
                v is None for v in (p0, p1p, p1t)) else None
        if p0 is None or p1p is None:
            return None
        if not p1p and p1t is not None:
            return None
        if p1p and p1t is None:
            return None
        return {"commit_pick": "part0" if p0 else "none",
                "commit_time_pick": "part1"
                if p1p and p1t else "none"}
    if method == "build_time":
        names = ("build_info_is_dict", "build_info_value_is_str",
                 "build_info_value_truthy", "ui2_is_file",
                 "ui2_mtime_truthy", "console_is_file",
                 "console_mtime_truthy", "git_commit_time_truthy",
                 "pyproject_mtime_truthy")
        v = {n: _sb(f, n) for n in names}
        if "bad" in v.values() or v["build_info_is_dict"] is None:
            return None
        chain = names[3:]
        if not v["build_info_is_dict"]:
            if v["build_info_value_is_str"] is not False \
                    or v["build_info_value_truthy"] is not None:
                return None
        else:
            if v["build_info_value_is_str"] is None:
                return None
            if not v["build_info_value_is_str"]:
                if v["build_info_value_truthy"] is not None:
                    return None
            else:
                if v["build_info_value_truthy"] is None:
                    return None
                if v["build_info_value_truthy"]:
                    return {"source": "build_info"} if all(
                        v[n] is None for n in chain) else None
        for source, isf, mt, later in (
                ("ui2_workbench", "ui2_is_file", "ui2_mtime_truthy",
                 chain[2:]),
                ("console_dist", "console_is_file",
                 "console_mtime_truthy", chain[4:])):
            if v[isf] is None:
                return None
            if not v[isf]:
                if v[mt] is not None:
                    return None
                continue
            if v[mt] is None:
                return None
            if v[mt]:
                return {"source": source} if all(
                    v[n] is None for n in later) else None
        if v["git_commit_time_truthy"] is None:
            return None
        if v["git_commit_time_truthy"]:
            return {"source": "git_commit"} if \
                v["pyproject_mtime_truthy"] is None else None
        if v["pyproject_mtime_truthy"] is None:
            return None
        return {"source": "pyproject_mtime"
                if v["pyproject_mtime_truthy"] else "unknown"}
    if method in ("collect_stamped", "collect_identity"):
        ident = [_sb(f, n) for n in (
            "commit_truthy", "build_time_truthy",
            "build_time_utc_truthy")]
        if "bad" in ident:
            return None
        if method == "collect_identity":
            if type(f.get("commit_truthy")) is not bool:
                return None
            seen = False
            for value in ident:
                if seen:
                    if value is not None:
                        return None
                elif value is None:
                    return None
                elif value:
                    seen = True
            return {"identity": seen}
        root_none = _rb(f, "root_is_none")
        outcome, isd = f.get("payload_outcome"), _sb(
            f, "payload_is_dict")
        if "bad" in (root_none, isd) or outcome not in (
                "not_read", "error", "value"):
            return None
        if root_none:
            return {"stamped_source": "runtime"} \
                if outcome == "not_read" and isd is None \
                and all(v is None for v in ident) else None
        if outcome == "error":
            return {"stamped_source": "empty"} if isd is None \
                and all(v is None for v in ident) else None
        if outcome != "value" or isd is None:
            return None
        if not isd:
            return {"stamped_source": "empty"} \
                if all(v is None for v in ident) else None
        seen = False
        for value in ident:
            if seen:
                if value is not None:
                    return None
            elif value is None:
                return None
            elif value:
                seen = True
        return {"stamped_source": "payload" if seen else "empty"}
    if method == "collect_final":
        ident = _rb(f, "identity")
        sbt = _sb(f, "stamped_build_time_truthy")
        backend, root_none = _rb(f, "backend_version_truthy"), \
            _rb(f, "root_is_none")
        if "bad" in (ident, sbt, backend, root_none):
            return None
        if not ident and sbt is not None:
            return None
        if ident and sbt is None:
            return None
        return {
            "build_time_pick": "chain" if not ident else
            "stamped_build_time" if sbt else "stamped_build_time_utc",
            "build_source_pick": "build_info_file" if ident else "chain",
            "commit_pick": "stamped" if ident else "git",
            "backend_pick": "stamped" if backend else "version",
            "dirs_pick": "global" if root_none else "base"}
    return None


def about_verdict_or_none(
        verdict: Any, method: str, facts: Any) -> Optional[dict]:
    """Exact TS about verdict for the staged facts."""
    if type(facts) is not dict or type(method) is not str:
        return None
    return _exact2(verdict, _about_expected(method, facts))


_TEXT_MAX = 256


def judged_desktop_text(value: Any, limit: int = _TEXT_MAX) \
        -> Optional[str]:
    """Exact bounded single-line text; garbage reads None."""
    if type(limit) is not int:
        return None
    if type(value) is not str or not value or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def judged_port(value: Any) -> Optional[int]:
    """Exact TCP port; garbage/bool/out-of-range reads None."""
    return int_in_range_or_none(value, 1, 65535)


def judged_desktop_root(value: Any) -> Optional[Path]:
    """Exact bounded root path; delegates boot root authority."""
    from src.common.boot_value import judged_root

    return judged_root(value)


def clean_ps_rows(rows: Any, limit: int = 1000) -> list:
    """Bounded PowerShell rows: exact keys/values, secret keys
    dropped (redaction authority), containers never ride out."""
    from src.common.redaction import _is_secret_key

    if type(rows) is not list or type(limit) is not int:
        return []
    out = []
    for row in rows[:limit]:
        if type(row) is not dict:
            continue
        clean = {}
        for key, value in row.items():
            if type(key) is not str or len(key) > 64 \
                    or _is_secret_key(key):
                continue
            if value is None or type(value) is bool:
                clean[key] = value
            elif type(value) is int and abs(value) <= 10 ** 12:
                clean[key] = value
            elif judged_desktop_text(value) is not None:
                clean[key] = value
        out.append(clean)
    return out


# --- firewall-check: residual listener/category/allow shapes ---

_CATEGORY_CANON = {
    "public": "Public",
    "private": "Private",
    "domainauthenticated": "DomainAuthenticated",
}


def judged_network_category_text(value: Any) -> Optional[str]:
    """Exact known network category; garbage/unknown reads None.

    Surrounding whitespace and case never hide a public
    network, and an arbitrary/secret-shaped string never
    rides back as a category."""
    if type(value) is not str or len(value) > 64:
        return None
    return _CATEGORY_CANON.get(value.strip().lower())


def judged_allow_answer(value: Any) -> Optional[bool]:
    """Exact PowerShell true/false answer; garbage reads None
    (unknown), never False (no allow rule)."""
    if type(value) is not str or len(value) > 16:
        return None
    text = value.strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    return None


def judged_listener_rows(
        rows: Any, port: Any) -> tuple[list, bool]:
    """Listener rows for exactly ``port`` with valid IP
    addresses (stdlib ipaddress authority). Returns
    ``(kept, dropped_any)``; wrong-port, garbage-address,
    bool-port and container rows never count as listening."""
    import ipaddress

    if type(rows) is not list or judged_port(port) is None:
        dropped = bool(rows) if type(rows) in (
            str, bytes, list, tuple, dict, set, frozenset,
            int, float, bool) else rows is not None
        return [], dropped
    kept: list = []
    dropped = False
    for row in rows[:1000]:
        if type(row) is not dict \
                or type(row.get("LocalPort")) is not int \
                or row.get("LocalPort") != port:
            dropped = True
            continue
        addr = row.get("LocalAddress")
        if type(addr) is not str or len(addr) > 64:
            dropped = True
            continue
        try:
            ip = ipaddress.ip_address(addr.strip())
        except ValueError:
            dropped = True
            continue
        clean = dict(row)
        clean["LocalAddress"] = str(ip)
        kept.append(clean)
    return kept, dropped


def listener_is_loopback(address: Any) -> bool:
    """True only for a valid loopback IP (127.0.0.0/8, ::1,
    IPv4-mapped loopback); garbage/unspecified read False."""
    import ipaddress

    if type(address) is not str or len(address) > 64:
        return False
    try:
        ip = ipaddress.ip_address(address.strip())
    except ValueError:
        return False
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return bool(ip.is_loopback)


# Tauri audit (20261229, queue 100, MIT/Apache-2.0 dual design
# learned, logo CC-BY-NC-ND not taken, no code copied): v2
# replaced the v1 monolithic allowlist with Permissions /
# Capabilities / Scopes -- a capability binds named permissions
# to exact windows/webviews, a window matching no capability has
# no IPC access at all, allow and deny merge as unions with deny
# effective, and scopes bound what a granted permission may touch.
# Jarvis judgement is stricter where Hughes rules demand it:
# window labels are exact (no glob grants), remote-origin content
# never invokes native commands, and an unbounded scope refuses.
# Garbage never invokes.


_SHELL_WINDOW_RE = re.compile(r"[A-Za-z0-9_.\-]{1,64}")
_SHELL_PERMISSION_RE = re.compile(
    r"[a-z0-9_\-]{1,32}(:[a-z0-9_\-]{1,48}){1,3}")
SHELL_CAPABILITY_ORIGINS = frozenset({"local", "remote"})
SHELL_CAPABILITY_SCOPES = frozenset({"bounded", "unbounded"})


def _shell_name_list(value, pattern):
    if type(value) is not list or len(value) > 64:
        return None
    for item in value:
        if type(item) is not str or not pattern.fullmatch(item):
            return None
    return value


def judged_shell_capability(*, window_label, capability_windows,
                            permission, allow, deny, origin, scope):
    if type(window_label) is not str \
            or not _SHELL_WINDOW_RE.fullmatch(window_label):
        return None
    windows = _shell_name_list(capability_windows, _SHELL_WINDOW_RE)
    allowed = _shell_name_list(allow, _SHELL_PERMISSION_RE)
    denied = _shell_name_list(deny, _SHELL_PERMISSION_RE)
    if windows is None or allowed is None or denied is None:
        return None
    if type(permission) is not str \
            or not _SHELL_PERMISSION_RE.fullmatch(permission):
        return None
    if type(origin) is not str \
            or origin not in SHELL_CAPABILITY_ORIGINS:
        return None
    if type(scope) is not str or scope not in SHELL_CAPABILITY_SCOPES:
        return None
    if origin == "remote":
        return "refuse_remote_origin"
    if window_label not in windows:
        return "refuse_no_capability"
    if permission in denied:
        return "refuse_denied"
    if permission not in allowed:
        return "refuse_not_granted"
    if scope == "unbounded":
        return "refuse_unbounded_scope"
    return "invoke_allowed"


def shell_capability_may_invoke(outcome) -> bool:
    return type(outcome) is str and outcome == "invoke_allowed"
# --- Electron audit (queue 101, 2026-12-29): renderer hardening ---
# Electron's security checklist (MIT design): context isolation,
# sandbox and webSecurity on, Node integration / insecure content /
# experimental features off, IPC sender validated. Defaults are not
# a verdict: every flag must be stated explicitly so review can see
# it; unstated hardening never loads, garbage reads None.


_RENDERER_FLAGS = {
    "context_isolation": (True, "refuse_no_context_isolation"),
    "sandbox": (True, "refuse_no_sandbox"),
    "node_integration": (False, "refuse_node_integration"),
    "web_security": (True, "refuse_web_security_off"),
    "allow_running_insecure_content": (False, "refuse_insecure_content"),
    "experimental_features": (False, "refuse_experimental_features"),
}
_CONTENT_KINDS = ("local", "remote")
_ORIGIN_MAX = 256


def judged_renderer_hardening(prefs: Any, content_kind: Any) -> Optional[str]:
    """Named verdict for a desktop renderer window's hardening.

    Exact flag set, exact bool types, local/remote content only.
    Missing flag -> refuse_unstated_hardening; weakened flag ->
    its named refusal; any other shape -> None (never loads).
    """
    if type(prefs) is not dict or type(content_kind) is not str \
            or content_kind not in _CONTENT_KINDS:
        return None
    if set(prefs) - set(_RENDERER_FLAGS):
        return None
    if set(prefs) != set(_RENDERER_FLAGS):
        return "refuse_unstated_hardening"
    for name, (want, refusal) in _RENDERER_FLAGS.items():
        value = prefs[name]
        if type(value) is not bool:
            return None
        if value is not want:
            return refusal
    return "allow_hardened"


def renderer_may_load(prefs: Any, content_kind: Any) -> bool:
    return judged_renderer_hardening(prefs, content_kind) == "allow_hardened"


def judged_ipc_sender(sender: Any, allowed: Any) -> Optional[str]:
    """Named verdict for an IPC message sender origin.

    Exact allowlist match only; wildcard/empty/garbage allowlists
    read None and never grant (renderer is never a trusted caller
    by default).
    """
    if type(sender) is not str or not sender or len(sender) > _ORIGIN_MAX:
        return None
    if type(allowed) is not list or not allowed or len(allowed) > 64:
        return None
    for origin in allowed:
        if (type(origin) is not str or not origin
                or len(origin) > _ORIGIN_MAX or "*" in origin):
            return None
    if sender in allowed:
        return "allow_sender"
    return "refuse_untrusted_sender"


def ipc_sender_may_call(sender: Any, allowed: Any) -> bool:
    return judged_ipc_sender(sender, allowed) == "allow_sender"


# --- Wails audit (queue 102, 2026-12-29): bound-method exposure ---
# Wails (MIT design) generates frontend bindings for every
# exported method on a bound struct/service, reachable from any
# page or frame in the window: exported == public API surface.
# Jarvis judgement is stricter: only an explicit allowlist binds,
# remote-origin content never calls bound methods, and sensitive
# effects (payment/delete/publish/terminal/outbound) never ride
# a direct binding -- they go through the approval gate.
# Garbage reads None and never calls.

_BOUND_METHOD_RE = re.compile(r"[A-Z][A-Za-z0-9]{0,63}")
_BOUND_EFFECTS = ("read", "write", "sensitive")


def judged_bound_method_exposure(method: Any, allowlist: Any,
                                 origin: Any, effect: Any) \
        -> Optional[str]:
    """Named verdict for exposing a native method to the webview.

    Exact exported name, exact bounded duplicate-free allowlist
    (no wildcards), local/remote origin, read/write/sensitive
    effect. Anything else -> None (never calls).
    """
    if type(method) is not str or not method or len(method) > 64:
        return None
    if type(allowlist) is not list or not allowlist \
            or len(allowlist) > 128:
        return None
    for name in allowlist:
        if type(name) is not str \
                or not _BOUND_METHOD_RE.fullmatch(name):
            return None
    if len(set(allowlist)) != len(allowlist):
        return None
    if origin not in _CONTENT_KINDS or effect not in _BOUND_EFFECTS:
        return None
    if not _BOUND_METHOD_RE.fullmatch(method):
        if method[0].islower() and method.isalnum():
            return "refuse_unexported"
        return None
    if origin == "remote":
        return "refuse_remote_origin"
    if method not in allowlist:
        return "refuse_not_bound"
    if effect == "sensitive":
        return "refuse_sensitive_needs_approval"
    return "allow_bound_call"


def bound_method_may_call(method: Any, allowlist: Any,
                          origin: Any, effect: Any) -> bool:
    return judged_bound_method_exposure(
        method, allowlist, origin, effect) == "allow_bound_call"
# --- Flutter audit (queue 103, 2026-12-29): channel + build mode ---
# Flutter (BSD-3-Clause design): platform channels carry a unique
# reverse-domain prefix so plugins cannot collide or impersonate,
# hot reload and assertions are debug-only, the debug banner never
# ships in release, and --obfuscate is only valid together with
# --split-debug-info. Defaults are not a verdict: every build
# feature must be stated explicitly; garbage reads None.


_CHANNEL_RE = re.compile(
    r"[a-z][a-z0-9]*(\.[a-z][a-z0-9]*)+/[a-z][a-z0-9_.\-]{0,63}")
_METHOD_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
_CHANNEL_MAX = 256
_BUILD_MODES = ("debug", "profile", "release")
_BUILD_FEATURES = ("hot_reload", "debug_banner", "assertions",
                   "obfuscate", "split_debug_info")


def judged_platform_channel(channel: Any, method: Any,
                            allowed: Any) -> Optional[str]:
    """Named verdict for a platform-channel call.

    Channel must be reverse-domain namespaced (prefix/name) and on
    the exact allowlist; wildcard/empty/garbage allowlists and
    malformed methods read None and never call.
    """
    if type(channel) is not str or not channel \
            or len(channel) > _CHANNEL_MAX:
        return None
    if type(method) is not str or not _METHOD_RE.fullmatch(method):
        return None
    if type(allowed) is not list or not allowed or len(allowed) > 64:
        return None
    for name in allowed:
        if type(name) is not str or not name \
                or len(name) > _CHANNEL_MAX or "*" in name:
            return None
    if not _CHANNEL_RE.fullmatch(channel):
        return "refuse_unnamespaced_channel"
    if channel not in allowed:
        return "refuse_unregistered_channel"
    return "allow_channel_call"


def channel_may_call(channel: Any, method: Any, allowed: Any) -> bool:
    return judged_platform_channel(
        channel, method, allowed) == "allow_channel_call"


def judged_build_mode(mode: Any, features: Any) -> Optional[str]:
    """Named verdict for a cross-platform build configuration.

    Exact feature set, exact bool types, debug/profile/release
    only. Missing feature -> refuse_unstated_build_features;
    mode violations -> their named refusals; garbage -> None.
    """
    if type(mode) is not str or mode not in _BUILD_MODES \
            or type(features) is not dict:
        return None
    if set(features) - set(_BUILD_FEATURES):
        return None
    if set(features) != set(_BUILD_FEATURES):
        return "refuse_unstated_build_features"
    for name in _BUILD_FEATURES:
        if type(features[name]) is not bool:
            return None
    if features["hot_reload"] and mode != "debug":
        return "refuse_hot_reload_non_debug"
    if features["assertions"] and mode != "debug":
        return "refuse_assertions_non_debug"
    if features["debug_banner"] and mode == "release":
        return "refuse_debug_banner_release"
    if features["obfuscate"] and not features["split_debug_info"]:
        return "refuse_obfuscate_without_split_debug_info"
    return "allow_build"


def build_may_ship(mode: Any, features: Any) -> bool:
    return judged_build_mode(mode, features) == "allow_build"
