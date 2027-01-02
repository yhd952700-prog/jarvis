"""obsidian-skills status single exit (SBOM batch 37).

obsidian-skills plugin 1.2.4 at pinned commit
43d0e1faa2c671b07264 (obsidianmd/obsidian-skills, MIT
verbatim LICENSE "Copyright (c) 2026 Steph Ango
(@kepano)" read at the pin) is proven whole in the
batch 37 Actions POC (30 files fetched whole, 7
skills frontmatter name matching directory, plugin
and marketplace manifests parsed). Proprietary
Obsidian app and paid Sync/Publish headless paths
never taken. Division: shipped note_value
judged_vault_file_write stays sole vault write
admission authority and the Jarvis skill catalogue
stays sole shipped skill authority -- queue class-2
pinned preset only, not bundled, no bulk skill
import, src zero import. This exit only reports
status; it never runs obsidian-skills. Wiring needs
Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["obsidian_skills_status"]


def obsidian_skills_status() -> Dict[str, Any]:
    return cli_tool_status(
        'obsidian-skills', 'MIT', '1.2.4',
        'obsidian-skills',
        'status only; vault-skills preset, note_value '
        'stays sole vault write admission, skill '
        'catalogue sole shipped skill authority, '
        'wiring needs QG/Hughes ruling')
