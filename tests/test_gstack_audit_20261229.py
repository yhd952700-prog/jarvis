"""Guard: hard-deny tier (gstack audit 2026-12-29, MIT design).

gstack careful HIGH tier is denied, not asked: recursive delete of
root/home/system/personal dirs, force-push to main/master, disk
wipe.  Jarvis danger layer only asked.  Scratch deletes and
force-with-lease are never hard-denied; garbage reads None.
"""
from src.common.command_value import hard_deny_name


def test_recursive_delete_catastrophe_denied():
    assert hard_deny_name("rm -rf /") == "rm-root-home-system"
    assert hard_deny_name("rm -rf ~") == "rm-root-home-system"
    assert hard_deny_name("sudo rm -fr /etc") == "rm-root-home-system"
    assert hard_deny_name("rm -r ~/.ssh") == "rm-root-home-system"
    assert hard_deny_name("rm --recursive --force /home") == "rm-root-home-system"


def test_scratch_and_project_delete_not_hard_denied():
    assert hard_deny_name("rm -rf /tmp/build-x") is None
    assert hard_deny_name("rm -rf ./node_modules") is None
    assert hard_deny_name("rm notes.txt") is None
    assert hard_deny_name("echo rm -rf /") is None


def test_force_push_main_denied_lease_not():
    assert hard_deny_name("git push --force origin main") == "force-push-default"
    assert hard_deny_name("git push -f origin master") == "force-push-default"
    assert hard_deny_name("git push --force-with-lease origin main") is None
    assert hard_deny_name("git push --force origin feature-x") is None


def test_disk_wipe_denied_garbage_none():
    assert hard_deny_name("dd if=/dev/zero of=/dev/sda bs=1M") == "disk-wipe"
    assert hard_deny_name("mkfs.ext4 /dev/nvme0n1") == "disk-wipe"
    assert hard_deny_name("dd if=in.iso of=/tmp/out.iso") is None
    assert hard_deny_name("") is None
    assert hard_deny_name(None) is None
    assert hard_deny_name(123) is None
