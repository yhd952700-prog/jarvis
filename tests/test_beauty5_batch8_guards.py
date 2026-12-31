"""Beauty5 batch8 guard: fold state/DOM must not diverge.

Sweep of every controlled <details> + programmatic-expansion path.
Two latent batch7-class divergences pinned here: profile adv-sub
onToggle recorded open but never close (programmatic reopen with the
same openGroup would not re-render), and host pluginToggle changed
state without re-rendering on a programmatic call.
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PROFILE = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
    encoding="utf-8", errors="ignore")
CARDS = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
    encoding="utf-8", errors="ignore")
HOST = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8", errors="ignore")


def test_profile_adv_sub_toggle_symmetric():
    assert "else if (openGroup === i) setOpenGroup(-1)" in PROFILE


def test_plugin_fold_programmatic_toggle_rerenders():
    assert 'data-fold-id="plugin"' in CARDS
    assert 'details[data-fold-id="plugin"]' in HOST
    assert "el.open!==pluginSt.open" in HOST
