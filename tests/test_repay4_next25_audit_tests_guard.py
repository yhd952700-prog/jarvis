"""repay4-next25: tests of deleted src.audit must go with the face.

src.audit was truly deleted (kernels/audit is sole authority) but
top-level ``from src.audit...`` imports remained in 7 test files, so
CI collection dies on them. Pure deleted-face file is deleted;
mixed files keep their live tests, only deleted-face tests cut.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DELETED = ["tests/test_audit_check_c_20261227.py"]
MIXED = {
    "tests/test_audit_check_b_20261226.py": [
        "test_trail_hash_covers_all_fields_and_secret_shape",
        "test_crypto_logger_shape_and_limit",
    ],
    "tests/test_audit_check_d_20261227.py": [
        "test_exact_shapes_no_evil_hooks",
        "test_ai_emit_reason_redacted",
    ],
    "tests/test_be_suggest_b.py": [
        "test_scan_clean_and_eicar",
        "test_scan_macro_and_traversal",
        "test_version_registry_rollback",
    ],  # test_provenance deleted shard43 (orphan spec), guard follows
    "tests/test_legalhold_check_20261226.py": [
        "test_global_scope_case_variants_protect_everything",
        "test_audit_policy_legal_hold_actually_blocks_apply_retention",
    ],
    "tests/test_legalhold_check_b_20261228.py": [
        "test_deserialize_shadow_hold_key_and_shadow_held_state_not_dropped",
    ],
    "tests/test_fault_hardening.py": [
        "test_memory_store_write_failure_is_readable_and_keeps_old_rows",
        "test_upgrade_is_exclusive_across_threads",
    ],
}


def test_audit_only_test_deleted():
    present = [rel for rel in DELETED if (ROOT / rel).exists()]
    assert present == []


def test_mixed_files_no_deleted_audit_import_and_live_tests_kept():
    offenders = []
    for rel, live in MIXED.items():
        text = (ROOT / rel).read_text(encoding="utf-8")
        if "src.audit" in text or "src/audit" in text:
            offenders.append(f"{rel}:src.audit")
        for name in live:
            if f"def {name}" not in text:
                offenders.append(f"{rel}:missing {name}")
    assert offenders == []
