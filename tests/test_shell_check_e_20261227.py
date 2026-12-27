"""shell-check-e: verdict backfill judged (2026-12-27).

Tampered TS verdicts reached the caller unjudged: history
start=-1 wrapped to the last entry with fake counts, help
detail with no command crashed, garbage actions fell through
to set/execute/help branches, record="false" recorded, fake
status/vars counts rode, container exit_code returned.
Only exact TS shapes consistent with staged facts pass;
garbage is a neutral contract refusal, fail-closed.
"""
import pytest

from src.dual_engine.shell_cli_judgement import (
    ShellCliClient,
    ShellCliContractError,
)

SECRET = {"api_key": "SECRET"}


def call(method, params, verdict):
    client = ShellCliClient(
        lambda request: {"ok": True, "result": verdict})
    return client.call(method, "global_legacy", params)


def refused(method, params, verdict):
    with pytest.raises(ShellCliContractError):
        call(method, params, verdict)


def test_history_verdict_judged():
    params = {"args_truthy": False, "args_error": None,
              "limit_value": None, "limit_error": None,
              "history_len": 3, "len_error": None}
    assert call("history", params,
                {"action": "slice", "start": 1, "count": 2,
                 "total": 3})["start"] == 1
    refused("history", params,
            {"action": "slice", "start": -1, "count": 999,
             "total": 999})
    refused("history", params,
            {"action": "slice", "start": SECRET, "count": 1,
             "total": 3})
    refused("history", params,
            {"action": "raise", "source": SECRET})
    refused("history", params,
            {"action": "raise", "source": "limit"})
    refused("history", params, {"action": "garbage"})
    refused("history", params,
            {"action": "slice", "start": 0, "count": 3,
             "total": 3, "extra": SECRET})


def test_help_verdict_judged():
    entries = [{"name_token": 0, "name_rank": 0,
                "cat_token": 0, "cat_rank": 0},
               {"name_token": 0, "name_rank": 0,
                "cat_token": 0, "cat_rank": 0},
               {"name_token": 1, "name_rank": 1,
                "cat_token": 0, "cat_rank": 0}]
    params = {"args_truthy": False, "args_error": None,
              "target_error": None, "target_truthy_error": None,
              "target_present": False, "target_match": -1,
              "entries": entries, "entries_error": None,
              "sort_error": None}
    ok = call("help", params,
              {"action": "list", "total": 2,
               "groups": [{"cat_token": 0,
                           "name_tokens": [0, 1]}]})
    assert ok["total"] == 2
    refused("help", params, {"action": "detail", "entry": 0})
    refused("help", params,
            {"action": "list", "total": 999,
             "groups": [{"cat_token": 999,
                         "name_tokens": [-1]}]})
    refused("help", params,
            {"action": "garbage", "total": SECRET, "groups": []})
    refused("help", params,
            {"action": "list", "total": 2,
             "groups": [{"cat_token": 0,
                         "name_tokens": [0, 0]}]})


def test_execute_verdict_judged():
    params = {"strip_error": None, "empty_error": None,
              "stripped_empty": False, "split_error": None,
              "parts0_error": None, "lower_error": None,
              "args_slice_error": None, "get_error": None,
              "cmd_present": True, "cmd_truthy_error": None}
    assert call("execute_plan", params,
                {"action": "call", "record": True})
    refused("execute_plan", params,
            {"action": "garbage", "record": "false"})
    refused("execute_plan", params,
            {"action": "unknown", "record": True})
    refused("execute_plan", params, {"action": "empty"})
    refused("execute_plan", params,
            {"action": "raise", "source": "split",
             "record": True})
    refused("execute_wrap", {"handler_error": True},
            {"action": "garbage"})
    refused("execute_wrap", {"handler_error": False},
            {"action": "wrap_error"})
    assert call("execute_wrap", {"handler_error": True},
                {"action": "wrap_error"})


def test_set_unimplemented_verdict_judged():
    refused("set", {"args_len": 1, "args_len_error": None},
            {"action": "garbage"})
    refused("set", {"args_len": 1, "args_len_error": None},
            {"action": "set"})
    assert call("set", {"args_len": 1, "args_len_error": None},
                {"action": "usage"})
    params = {"args_truthy": False, "args_error": None,
              "first_eq_help": None, "first_error": None}
    refused("unimplemented", params, {"action": "garbage"})
    refused("unimplemented", params,
            {"action": "not_implemented"})
    assert call("unimplemented", params, {"action": "help"})


def test_assemble_verdict_judged():
    refused("assemble",
            {"kind": "status", "commands_executed": 1,
             "history_size": 3, "variables_count": 2,
             "running": True},
            {"shape": "status", "commands_executed": 1,
             "history_size": 999, "variables_count": SECRET,
             "running": True})
    refused("assemble", {"kind": "vars", "count": 1},
            {"shape": "vars", "count": 999})
    refused("assemble", {"kind": "exit"}, {"shape": "exit"})
    refused("assemble", {"kind": "exit"},
            {"shape": "exit", "running": True,
             "commands_executed": None})
    assert call("assemble", {"kind": "exit"},
                {"shape": "exit", "running": False,
                 "commands_executed": None})


def test_handle_verdict_judged():
    params = {"truthy": True, "truthy_error": None,
              "eq_start": False, "eq_start_error": None,
              "eq_exec": False, "eq_exec_error": None,
              "eq_history": False, "eq_history_error": None,
              "eq_help": False, "eq_help_error": None}
    assert call("handle_plan", params, {"action": "unknown"})
    refused("handle_plan", params, {"action": "garbage"})
    refused("handle_plan", params, {"action": "interactive"})
    refused("handle_plan", params,
            {"action": "raise", "source": SECRET})
    refused("handle_outcome", {"outcome": "unknown"},
            {"exit_code": SECRET, "print_kind": "unknown"})
    refused("handle_outcome", {"outcome": "ok"},
            {"exit_code": 999, "print_kind": "result"})
    assert call("handle_outcome", {"outcome": "ok"},
                {"exit_code": 0, "print_kind": "result"})
