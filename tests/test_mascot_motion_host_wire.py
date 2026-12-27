"""Host wiring: mascot motion status reaches space members / notify / profile.

Island side already renders av-anim-<status> from these fields
(org-stage sp-member m.status, notify toast t.status, profile
data.status); the host snapshots must fill them from the single
statusOf authority, never guessed. Both index entries stay in sync.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENTRIES = ["ui2-clean/index.html", "ui2-workbench/index.html"]


def _host(path):
    return (ROOT / path).read_text(encoding="utf-8", errors="ignore")


def test_entries_in_sync():
    a, b = (_host(p) for p in ENTRIES)
    assert a == b


def test_space_members_carry_status():
    for p in ENTRIES:
        s = _host(p)
        assert "members:groups[d].map(function(id){var b=badgeOf(id),av=memberAvatar(id);" in s
        assert "status:statusOf(emp(id)),badgeLabel:b.n" in s, p


def test_notify_toast_carry_status():
    for p in ENTRIES:
        s = _host(p)
        # budget popup sender status from statusOf authority
        assert 'avatarAlt:av?av.alt:"",status:statusOf(e),actionLabel:"查看用量"' in s, p
        # toast store keeps it, render passes it to notify island (t.status)
        assert 'avatarAlt:o.avatarAlt||"",status:o.status||"idle",' in s, p
        assert "body:t.body,avatarSrc:t.avatarSrc,avatarAlt:t.avatarAlt,status:t.status," in s, p


def test_profile_snapshot_carry_status():
    for p in ENTRIES:
        s = _host(p)
        seg = s[s.index("function profileSnapshot(e)"):][:900]
        assert "status:statusOf(e),statusLabel:STATES[statusOf(e)].n," in seg, p
