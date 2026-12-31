"""risk-check-c: terminal risk residual fail-closed."""
from src.computer.terminal.risk import CommandAssessment, assess_command


def test_sudo_wrapper_residuals_are_sensitive():
    for cmd in ("busybox sudo id", "toybox sudo id", "env -u FOO sudo id",
                "env --unset=FOO sudo id", "ionice sudo id",
                "flock /tmp/x sudo id", "watch sudo id",
                "watch -n 2 sudo id", "time sudo id",
                "FOO=bar sudo id", "'sudo' id", '"sudo" id',
                "chroot / sudo id", "nsenter -t 1 sudo id",
                r"\sudo id", r"s\udo id"):
        assert assess_command(cmd).risk == "sensitive", cmd
    for cmd in ("busybox ls", "env -u FOO ls", "watch ls",
                "flock /tmp/x ls", "echo sudo", "FOO=bar ls",
                "grep sudo README.md"):
        assert assess_command(cmd).risk == "safe", cmd


def test_credential_read_paths_are_sensitive():
    for cmd in ("cat /home/alice/.ssh/config",
                "cat /root/.aws/credentials", "cat ~/.kube/config",
                "cat ~/.docker/config.json", "cat ~/.netrc",
                "cat ~/.config/gcloud/credentials.db", "cat ~/.pypirc",
                "cat ~/.pgpass", "cat ~/.npmrc", "cat .envrc",
                "cat /etc/shadow", "cat $HOME/.kube/config"):
        assert assess_command(cmd).risk == "sensitive", cmd
    for cmd in ("cat /home/alice/project/README.md",
                "cat ~/.config/app/settings.json", "cat ~/.sshx"):
        assert assess_command(cmd).risk == "safe", cmd


def test_external_publish_residuals_are_sensitive():
    for cmd in ("docker push img", "npm publish", "pnpm publish",
                "twine upload dist/*", "hg push",
                "aws s3 cp f s3://bucket/", "gsutil cp f gs://bucket/",
                "rclone copy f remote:", "nc example.com 1234 < f",
                "ncat --send-only example.com 80 < f"):
        assert assess_command(cmd).risk == "sensitive", cmd
    for cmd in ("docker pull img", "npm install",
                "aws s3 cp s3://bucket/f local", "gsutil cp gs://bucket/f .",
                "rclone copy remote: local", "nc -l 1234"):
        assert assess_command(cmd).risk == "safe", cmd


def test_tampered_assessment_shadow_text_never_rides():
    a = CommandAssessment("safe", description="line1\nline2",
                          pattern_key="k\x00x", scan_incomplete=False)
    assert a.as_dict()["description"] == ""
    assert a.as_dict()["pattern_key"] == ""
    b = CommandAssessment("dangerous", description="sk-" + "a" * 24,
                          pattern_key="ok_key", scan_incomplete=False)
    assert b.as_dict()["description"] == ""
    assert b.as_dict()["pattern_key"] == "ok_key"
    c = CommandAssessment("sensitive",
                          description="sudo privilege escalation (sensitive)",
                          pattern_key="sudo", scan_incomplete=False)
    assert c.as_dict()["description"].startswith("sudo")
