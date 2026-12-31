"""orphan cluster13 guard: root configs must not point at dead files.

pyproject/.env.example comments are the first thing a new operator reads;
a dead path or a false "wired" claim there sends them chasing ghosts.
Historical lines (replacement/deletion records) are exempt by marker.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ["pyproject.toml", ".env.example", "alembic.ini", ".flake8", "Makefile"]
PATH_RE = re.compile(
    r"(?<![\w./-])((?:src|scripts|tests|frontend|installer|packaging|assets|"
    r"sdk|sidecar|infra|examples|docs)/[\w./-]+\.(?:py|js|ts|tsx|json|ya?ml|"
    r"toml|md|sh|ps1|bat|iss|nsi|html|css|txt|ini|cfg))(?![\w])"
)
HISTORY_MARKERS = ("真替换", "已删", "墓碑", "tombstone")


def test_root_config_path_refs_exist():
    dead = []
    for name in CONFIGS:
        path = ROOT / name
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        for i, line in enumerate(lines, 1):
            if any(marker in line for marker in HISTORY_MARKERS):
                continue
            for match in PATH_RE.finditer(line):
                if not (ROOT / match.group(1)).exists():
                    dead.append(f"{name}:{i}:{match.group(1)}")
    assert dead == [], dead


def test_unwired_env_vars_stay_commented():
    lines = (ROOT / ".env.example").read_text(
        encoding="utf-8", errors="ignore"
    ).splitlines()
    unwired = set()
    active = set()
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#") and "未接线" in stripped:
            unwired.update(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", stripped))
        match = re.match(r"([A-Z][A-Z0-9_]*)=", stripped)
        if match:
            active.add(match.group(1))
    assert sorted(unwired & active) == []
