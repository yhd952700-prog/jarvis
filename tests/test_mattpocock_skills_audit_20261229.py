from src.common.skill_value import (
    judged_skill_pack_admission,
    skill_pack_may_install,
)

BASE = dict(source="mattpocock/skills", pinned_version="v1.3.2",
            bucket="promoted", skill_name="tdd",
            description_present=True, license_name="MIT",
            owner_approved=True, scripts_present=False,
            scripts_reviewed=False, install_count=1)


def test_pinned_promoted_skill_may_install():
    assert judged_skill_pack_admission(**BASE) == "install_skill"
    assert skill_pack_may_install(**BASE) is True


def test_unpinned_or_whole_pack_refuses():
    # Upstream installers default to floating main / whole pack.
    kw = {**BASE, "pinned_version": ""}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_unpinned_version"
    kw = {**BASE, "pinned_version": "latest"}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_unpinned_version"
    kw = {**BASE, "install_count": 39}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_whole_pack_install"
    assert skill_pack_may_install(**kw) is False


def test_unpromoted_bucket_and_no_description_refuse():
    for bucket in ("in_progress", "misc", "deprecated"):
        kw = {**BASE, "bucket": bucket}
        assert judged_skill_pack_admission(**kw) == \
            "refuse_unpromoted_bucket"
    kw = {**BASE, "description_present": False}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_no_trigger_description"


def test_unreviewed_scripts_and_unapproved_refuse():
    kw = {**BASE, "scripts_present": True}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_unreviewed_scripts"
    kw = {**BASE, "scripts_present": True,
          "scripts_reviewed": True}
    assert judged_skill_pack_admission(**kw) == "install_skill"
    kw = {**BASE, "owner_approved": False}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_owner_not_approved"
    kw = {**BASE, "license_name": "AGPL-3.0"}
    assert judged_skill_pack_admission(**kw) == \
        "refuse_restricted_license"


def test_garbage_reads_none_never_installs():
    for bad in (None, 1, True, [], {}):
        kw = {**BASE, "skill_name": bad}
        assert judged_skill_pack_admission(**kw) is None
        assert skill_pack_may_install(**kw) is False
    kw = {**BASE, "install_count": True}
    assert judged_skill_pack_admission(**kw) is None
