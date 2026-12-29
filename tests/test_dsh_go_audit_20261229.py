"""dsh-Go audit guard: companion host-mode judgement sole authority."""
from src.common.companion_value import (
    host_switch_may_run, judged_host_mode, stats_may_send)


def test_local_needs_no_pairing_remote_needs_paired_encrypted():
    assert judged_host_mode("local", paired=False,
                            encrypted=False) == "local"
    assert judged_host_mode("remote", paired=True,
                            encrypted=True) == "remote"
    assert judged_host_mode("remote_only", paired=True,
                            encrypted=True) == "remote_only"
    assert judged_host_mode("remote", paired=False,
                            encrypted=True) == "refuse"
    assert judged_host_mode("remote_only", paired=True,
                            encrypted=False) == "refuse"


def test_switch_never_orphans_running_task():
    assert host_switch_may_run("local", "remote", paired=True,
                               encrypted=True,
                               task_running=False) is True
    assert host_switch_may_run("local", "remote", paired=True,
                               encrypted=True,
                               task_running=True) is False
    assert host_switch_may_run("remote", "remote", paired=True,
                               encrypted=True,
                               task_running=True) is True


def test_stats_default_off_exact_opt_in_only():
    assert stats_may_send(True) is True
    assert stats_may_send(False) is False
    assert stats_may_send(None) is False


def test_garbage_reads_none_never_remote():
    assert judged_host_mode("Remote", paired=True,
                            encrypted=True) is None
    assert judged_host_mode("remote", paired=1,
                            encrypted=True) is None
    assert judged_host_mode(None) is None
    assert host_switch_may_run("local", "remote", paired="yes",
                               encrypted=True,
                               task_running=False) is False
    assert stats_may_send(1) is False
    assert stats_may_send("true") is False
