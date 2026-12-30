"""Dedup guards: one authority per duplicated manager/registry name."""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


_CACHE = {}


def _classes(name):
    if not _CACHE:
        import subprocess

        files = subprocess.run(
            ["git", "ls-files", "src"], cwd=ROOT, capture_output=True,
            text=True, check=True).stdout.splitlines()
        for rel in files:
            if not rel.endswith(".py"):
                continue
            tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    _CACHE.setdefault(node.name, []).append(rel)
    return _CACHE.get(name, [])


def test_single_api_key_manager():
    assert _classes("ApiKeyManager") == []
    assert _classes("APIKeyManager") == ["src/security/api_keys.py"]
    assert _classes("ApiKey") == []


def test_single_plugin_registry():
    assert _classes("PluginRegistry") == ["src/kernels/plugin/__init__.py"]
    assert not (ROOT / "src/plugins/registry.py").exists()


def test_cost_and_tool_names_unambiguous():
    # CLI reporting is not the tracking CostManager. The BaseTool
    # registry/executor twin face is retired (dedup-check-c): the
    # lifecycle ToolRegistry is the sole tool registry/executor.
    assert _classes("CostReportManager") == ["src/cli/cost_commands.py"]
    assert _classes("BaseToolRegistry") == []
    assert _classes("ToolExecutor") == []
    assert not (ROOT / "src/ai/tools/executor.py").exists()
    assert _classes("ToolRegistry") == ["src/ai/tool_registry.py"]
    # Sole tracking CostManager (dedup-check-b merged the twins):
    assert _classes("CostManager") == []  # repay4-next28: cost_manager deleted
    assert not (ROOT / "src/sre/cost/cost_manager.py").exists()


def test_kernel_registry_stale_instance_merges(tmp_path, monkeypatch):
    monkeypatch.setenv('AUDIT_DB_PATH', str(tmp_path/'audit.db'))
    from src.kernels.plugin import PluginRegistry

    first = PluginRegistry(registry_path=str(tmp_path))
    second = PluginRegistry(registry_path=str(tmp_path))
    first.register_plugin("Alpha", "1.0", "builtin", ["c"], "L3",
                          plugin_id="alpha")
    second.register_plugin("Beta", "1.0", "builtin", ["c"], "L3",
                           plugin_id="beta")
    third = PluginRegistry(registry_path=str(tmp_path))
    assert third.get_plugin("alpha") is not None
    assert third.get_plugin("beta") is not None
