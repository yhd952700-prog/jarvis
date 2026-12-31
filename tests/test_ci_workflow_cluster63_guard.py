"""Workflow cluster63: scheduled workflows pinned to the top of the hour.

GitHub delays or drops scheduled runs at peak load, and the top of
the hour is the peak: every repository that schedules ``0 * * * *``
competes for the same slot. The repo already knew this -- eight of
the eleven scheduled workflows are staggered off the hour (mirror-
liveness says so in its header: "off the top of the hour, when
registries are busiest"), but deployed-stack-verification (daily
05:00), verify_metrics_persist (daily 03:00) and
multiuser-acceptance (Mon 03:00) still sat exactly on minute 0, so
the three scheduled gates most likely to be silently delayed or
dropped were the ones nobody had staggered. A scheduled gate that
never fires looks exactly like a green one.

Rule: no scheduled workflow may use minute 0; hours and days are
unchanged, only the minute moves off the peak.
"""
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


def _schedules():
    files = sorted(WF.glob("*.yml"))
    assert len(files) >= 18, "workflow census shrank"
    for path in files:
        doc = yaml.safe_load(path.read_text())
        # YAML 1.1 parses the bare key `on` as boolean True.
        on = doc.get(True) or doc.get("on") or {}
        if not isinstance(on, dict):
            continue
        for entry in on.get("schedule") or []:
            yield path.name, str(entry.get("cron") or "")


def test_no_scheduled_workflow_on_top_of_hour():
    found = 0
    for wf, cron in _schedules():
        found += 1
        fields = cron.split()
        assert len(fields) == 5, f"{wf}: malformed cron {cron!r}"
        minute = fields[0]
        assert minute != "0", (
            f"{wf}: cron {cron!r} sits on the top of the hour; "
            "stagger the minute off the peak"
        )
        assert minute.isdigit() and 1 <= int(minute) <= 59, (
            f"{wf}: cron {cron!r} minute field must be a fixed "
            "off-peak minute, not a wildcard or step"
        )
    assert found >= 11, "scheduled-workflow census shrank"


def test_staggered_workflows_keep_their_hour_and_day():
    crons = dict()
    for wf, cron in _schedules():
        crons.setdefault(wf, []).append(cron)
    assert crons["deployed-stack-verification.yml"] == ["13 5 * * *"]
    assert crons["verify_metrics_persist.yml"] == ["19 3 * * *"]
    assert crons["multiuser-acceptance.yml"] == ["37 3 * * 1"]
