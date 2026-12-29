"""restore-check-k: bare-email identity, leet shadow archive keys,
unjudged directory/absent fields, fullwidth stamp, ADS/stage path."""
from pathlib import Path

from src.common.restore_value import (
    clean_archive_data, clean_trash_record, in_window,
    judged_commit_pairs, judged_entry_path, judged_restore_id,
    judged_sources, judged_window)


def test_bare_email_identity_keeps_labelled_refused():
    assert judged_restore_id("alice@example.com") == "alice@example.com"
    assert judged_sources(["alice@example.com", "alice"]) == [
        "alice@example.com", "alice"]
    trash = clean_trash_record({"account": "alice@example.com"})
    assert trash["account"] == "alice@example.com"
    assert clean_archive_data({"data": {
        "alice@example.com": {"exists": False}}})
    # labelled / secret-shaped still refused
    assert judged_restore_id("email:alice@example.com") is None


def test_leet_shadow_archive_keys_refused():
    for extra in ({"c0ntent": "evil"}, {"siz3_bytes": 999},
                  {"3xists": False}, {"typ3": "directory"},
                  {"d3leted": True}, {"machine_b0und": {"file": "x"}},
                  {"enc0ding": "utf-8"}, {"fil3s": {}},
                  {"modifi3d": 1}):
        assert clean_archive_data({"data": {"src": {
            "exists": True, "type": "file", "content": "hi",
            **extra}}}) is None, extra
    assert clean_archive_data({"data": {"src": {"exists": False}},
                               "d4ta": {"evil": 1}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "fil3s": {}, "files": {"a.txt": {"content": "x"}}}}}) is None


def test_directory_absent_fields_judged():
    secret = "sk-" + "a" * 32
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "path": secret,
        "files": {"a.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "path": "a•b",
        "files": {"a.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"s": {
        "exists": False, "path": secret}}}) is None
    assert clean_archive_data({"data": {"s": {
        "exists": False, "size_bytes": "999"}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "size_bytes": "999",
        "files": {"a.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "file_count": 999,
        "files": {"a.txt": {"content": "x"}}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "file_count": "1",
        "files": {"a.txt": {"content": "x"}}}}}) is None
    # producer shape keeps: file_count/size reconciled, modified epoch
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory", "path": "/tmp/d",
        "file_count": 1, "size_bytes": 1,
        "files": {"a.txt": {"content": "x", "size_bytes": 1,
                            "modified": 1700000000.0}}}}})
    assert clean_archive_data({"data": {"src": {
        "exists": True, "type": "file", "content": "hi",
        "modified": {"x": 1}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "files": {"a.txt": {"content": "x", "exists": False,
                            "type": "directory"}}}}}) is None
    assert clean_archive_data({"data": {"d": {
        "exists": True, "type": "directory",
        "files": {"a.txt": {"content": "x", "type": "garbage"}}}}}) is None


def test_fullwidth_stamp_reads_true():
    assert judged_window("２０２６-01-01", "") is not None
    assert judged_window("2026-01-01T００:00:00", "") is not None
    assert in_window("２０２６-01-01", "", "")
    assert judged_window("banana", "") is None


def test_ads_trailing_and_stage_path_refused():
    assert judged_entry_path("a.txt:evil") is None
    assert judged_entry_path("a.txt.") is None
    assert judged_entry_path("dir /a.txt") is None
    assert judged_entry_path("C:/dir/a.txt") == "C:/dir/a.txt"
    assert judged_entry_path("dir/a.txt") == "dir/a.txt"
    assert judged_commit_pairs(
        [(Path("/tmp/a•b.txt"), Path("/tmp/b.txt"))]) is None
    assert judged_commit_pairs(
        [(Path("/tmp/a.txt"), Path("/tmp/b.txt"))])
