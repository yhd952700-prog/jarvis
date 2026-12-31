"""Backend A40 guard: remaining ``read_text()`` whole-file reads bounded.

A39 capped manifest/store/registry ``read_text()`` faces; the same
spelling lived on in ai/gateway/desktop/diagnostics and friends --
stat-first faces whose cap was only a TOCTOU check (context
compression originals, host-command allowlist + its backup copy, ops
console state, builtin file read, sealed backup, qr rows, capability
map, recovery handoff, startup migration) and uncapped faces
(reasoned-reply plugin/encryption scans, team artifact read, build
info git files, desktop index.html, dual-engine gate source scan,
security cluster state, adapter/write-registry/risk/permission AST
scans, content patrol ledger, dated archive, upgrade record/manifest,
voice transcript/keywords). All now read through ``read_bounded_text``
at each face's existing cap (default 64MiB where none existed);
diagnostics index.html prefix-reads instead of loading then slicing.

Registered exclusions (whole-src census below): staged skill uploads
(already in memory, bounded at stage time), integrations client API
(not a file), /proc kernel-sized files, chaos-drill probe string and
its before/after sentinel, encryption decrypt_file (arbitrary-size
contract pair with encrypt_file).
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "src/ai/context_compression.py",
    "src/ai/host_command/allowlist.py",
    "src/ai/ops_console.py",
    "src/ai/reasoned_reply.py",
    "src/ai/runtime_self_protection.py",
    "src/ai/team_service.py",
    "src/ai/tools/builtin.py",
    "src/build_info.py",
    "src/cli/backup_commands.py",
    "src/desktop/diagnostics.py",
    "src/desktop/repair.py",
    "src/documents/qr_job.py",
    "src/dual_engine/gate.py",
    "src/gateway/recovery_handoff.py",
    "src/gateway/security_cluster.py",
    "src/integrations/adapter_contract.py",
    "src/integrations/write_registry.py",
    "src/intel/capabilities.py",
    "src/kernels/_risk_classification.py",
    "src/kernels/security/_permission_map.py",
    "src/tasks/content_patrol.py",
    "src/tasks/dated_archive.py",
    "src/upgrade/cli.py",
    "src/upgrade/manager.py",
    "src/upgrade/startup_migration.py",
    "src/voice/stt.py",
    "src/voice/wake.py",
]
EXCLUDED = {
    "src/gateway/skill_packages.py",
    "src/gateway/skills.py",
    "src/integrations/test_field.py",
    "src/observability/death_report.py",
    "src/reliability/chaos_drill.py",
    "src/security/encryption.py",
    "src/workers/process_supervisor.py",
}


def _read_text_calls(tree):
    return [
        node.lineno for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "read_text"
    ]


def _named_calls(tree, name):
    return sum(
        1 for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == name
    )


def test_no_read_text_left_and_bounded_authority_used():
    bounded = 0
    prefix = 0
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        assert _read_text_calls(tree) == [], (rel, _read_text_calls(tree))
        bounded += _named_calls(tree, "read_bounded_text")
        prefix += _named_calls(tree, "read_prefix_bytes")
    assert bounded >= 31
    assert prefix >= 1


def test_whole_src_read_text_only_in_registered_exclusions():
    offenders = {}
    for path in sorted((ROOT / "src").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel in EXCLUDED or rel == "src/common/atomic_write.py":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        calls = _read_text_calls(tree)
        if calls:
            offenders[rel] = calls
    assert offenders == {}


def test_read_bounded_text_semantics(tmp_path):
    from src.common.atomic_write import read_bounded_text, read_prefix_bytes

    small = tmp_path / "small.txt"
    small.write_text("hello", encoding="utf-8")
    assert read_bounded_text(small, 16) == "hello"
    assert read_prefix_bytes(small, 2) == b"he"

    grown = tmp_path / "grown.txt"
    grown.write_text("x" * 64, encoding="utf-8")
    try:
        read_bounded_text(grown, 16)
    except OSError:
        pass
    else:
        raise AssertionError("oversize read must raise OSError")
    # Prefix read of a longer file is not an error: the head is the answer.
    assert read_prefix_bytes(grown, 16) == b"x" * 16

    try:
        read_bounded_text(tmp_path / "missing.txt", 16)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("missing read must raise FileNotFoundError")

    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfe")
    try:
        read_bounded_text(bad, 16)
    except UnicodeDecodeError:
        pass
    else:
        raise AssertionError("strict decode must raise UnicodeDecodeError")
    assert read_bounded_text(bad, 16, errors="replace")
