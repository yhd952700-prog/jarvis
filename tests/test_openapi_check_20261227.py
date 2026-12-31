"""openapi-check 20261227 guards: residual exact/secret/unbounded shapes."""
import importlib.util
from pathlib import Path

import pytest

from src.common import backend_suggest_a as bsa
from src.common.backend_suggest_a import contract_status, generate_ts_client
from src.common.schema_value import openapi_paths_or_none


def _spec(paths, version="3.1.0"):
    return {"openapi": version, "paths": paths}


def test_garbage_version_and_path_shapes_refused():
    for version in ("3.", "3.evil", "3." + "9" * 100000,
                    "3.0\nsk-" + "A" * 24, "3.0.0 ", "v3.0.0", 3.1, None):
        with pytest.raises(ValueError):
            generate_ts_client(_spec({"/a": {"get": {}}}, version))
    for path in ("evil", "https://example.com/a", "/a b", '/a"b',
                 "/a\\b", "/a/../b", "/a/./b", "//a", "/a//b",
                 "/a?x=1", "/a#frag", "/{id", "/}", "/a/{id}/{id}",
                 "/a/{}", "/a/{id-name}", " /a ", "/a/%zz", ""):
        assert openapi_paths_or_none({"paths": {path: {"get": {}}}}) is None, path
    assert openapi_paths_or_none(
        {"paths": {"/a/{id}/b.json": {"get": {}}}}) is not None


def test_methods_and_path_item_garbage_not_silently_dropped():
    out = generate_ts_client(_spec({"/a": {"trace": {"operationId": "t"}}}))
    assert "API_OPERATION_COUNT = 1" in out and '"TRACE"' in out
    for item in ({"GET": {"operationId": "x"}},
                 {"connect": {}},
                 {"$ref": "#/components/pathItems/x"},
                 {"parameters": "garbage", "get": {}},
                 {"summary": ["x"], "get": {}},
                 {"unknown": {}, "get": {}}):
        assert openapi_paths_or_none({"paths": {"/a": item}}) is None, item
    # Duplicate operationIds must not be silently renamed away.
    assert openapi_paths_or_none({"paths": {
        "/a": {"get": {"operationId": "same"}},
        "/b": {"get": {"operationId": "same"}}}}) is None


def test_digit_operation_id_emits_valid_ts_name():
    out = generate_ts_client(_spec({"/a": {"get": {"operationId": "123abc"}}}))
    assert "\n  123abc:" not in out
    assert "op123abc:" in out


def test_contract_status_counts_cache_and_path_judged(tmp_path):
    spec = tmp_path / "spec.yaml"
    spec.write_text(
        'openapi: 3.0.0\npaths:\n  "/a: { method: x":\n    get: {}\n',
        encoding="utf-8")
    # Garbage path shape is unavailable, never substring-inflated.
    assert contract_status(spec) == {
        "available": False, "operations": 0, "paths": 0}
    spec.write_text(
        "openapi: 3.0.0\npaths:\n  /a:\n    get: {}\n  /b:\n    trace: {}\n",
        encoding="utf-8")
    assert contract_status(spec) == {
        "available": True, "operations": 2, "paths": 2}
    # Tampered cache recomputes instead of riding fake counts/keys.
    bsa._CONTRACT_CACHE["result"] = {
        "available": True, "operations": 99999, "paths": 99999,
        "extra": "x"}
    assert contract_status(spec) == {
        "available": True, "operations": 2, "paths": 2}
    for bad in (None, 123, "x", [], tmp_path):
        assert contract_status(bad) == {
            "available": False, "operations": 0, "paths": 0}
    link = tmp_path / "link.yaml"
    link.symlink_to(spec)
    assert contract_status(link)["available"] is False


def test_verify_script_compare_garbage_fail_closed():
    script = (Path(__file__).resolve().parent.parent
              / "scripts" / "verify_openapi_contract.py")
    if not script.is_file():
        pytest.skip("verify script not in sparse tree")
    loader = importlib.util.spec_from_file_location("voc_guard", script)
    voc = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(voc)
    runtime = {"paths": {"/a": {"get": {"operationId": "x"}}}}
    for committed in ({"paths": {"/a": 123}},
                      {"paths": ["/a"]},
                      {"paths": {123: {"get": {}}, "/a": {"get": {}}}},
                      [],
                      {"paths": {"/a": {"get": {"operationId": "x"}},
                                 "/a/": {"get": {"operationId": "y"}}}}):
        with pytest.raises(ValueError):
            voc.compare_contracts(runtime, committed)
    drift = voc.compare_contracts(
        {"paths": {"/a": {"trace": {}}}}, {"paths": {"/a": {}}})
    assert drift["method_drift"]
