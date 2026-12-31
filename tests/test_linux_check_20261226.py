"""linux-check guards: Linux admin verbs + XDG relative fail-closed."""
from src.computer.terminal.risk import assess_command


def _risk(cmd):
    return assess_command(cmd).risk


def test_linux_package_uninstall_gated_installs_left_alone():
    for cmd in (
        "apt remove -y curl", "apt-get purge nginx", "apt autoremove",
        "dnf remove curl", "yum erase curl", "pacman -R curl",
        "pacman -Rns curl", "zypper remove curl", "apk del curl",
        "snap remove foo", "flatpak uninstall foo", "dpkg -r curl",
        "dpkg --purge curl",
    ):
        assert _risk(cmd) in ("dangerous", "sensitive", "hardline"), cmd
    for cmd in ("apt update", "apt install -y curl", "dnf install curl",
                "pacman -S curl", "dpkg -l", "snap list", "ls -la",
                "cat /etc/os-release", "uname -a"):
        assert _risk(cmd) == "safe", cmd


def test_linux_service_and_session_admin_gated():
    for cmd in (
        "service nginx stop", "service nginx restart",
        "loginctl terminate-user bob", "loginctl kill-user bob",
        "loginctl poweroff", "loginctl reboot",
        "dbus-send --system --dest=org.freedesktop.systemd1 "
        "/org/freedesktop/systemd1 "
        "org.freedesktop.systemd1.Manager.StartUnit string:evil.service string:replace",
        "busctl call org.freedesktop.systemd1 /org/freedesktop/systemd1 "
        "org.freedesktop.systemd1.Manager StopUnit ss nginx.service replace",
        "journalctl --vacuum-time=1d", "journalctl --rotate",
        "crontab -r", "systemctl status nginx",
    ):
        expected = "safe" if cmd == "systemctl status nginx" else None
        if expected:
            assert _risk(cmd) == expected, cmd
        else:
            assert _risk(cmd) in ("dangerous", "sensitive", "hardline"), cmd
    assert _risk("journalctl -u nginx") == "safe"
    assert _risk("crontab -l") == "safe"
    assert _risk("loginctl list-sessions") == "safe"


def test_linux_network_firewall_kernel_admin_gated():
    for cmd in (
        "iptables -F", "iptables -A INPUT -j DROP", "nft flush ruleset",
        "ufw disable", "ufw allow 22", "firewall-cmd --add-port=22/tcp",
        "mount /dev/sda1 /mnt", "umount /mnt", "modprobe evil",
        "rmmod snd", "sysctl -w net.ipv4.ip_forward=1", "swapoff -a",
        "ip link set eth0 down", "ip addr add 1.2.3.4/24 dev eth0",
        "ip route add default via 1.1.1.1", "nmcli con down x",
        "setenforce 0", "aa-disable /etc/apparmor.d/x",
        "semanage permissive -a httpd_t", "setcap cap_net_raw+ep /tmp/x",
    ):
        assert _risk(cmd) in ("dangerous", "sensitive", "hardline"), cmd
    for cmd in ("iptables -L", "ip addr show", "sysctl net.ipv4.ip_forward",
                "mount", "lsmod", "ufw status"):
        assert _risk(cmd) == "safe", cmd


def test_linux_account_and_link_into_system_config_gated():
    for cmd in ("groupadd x", "groupdel x", "groupmod -n y x",
                "userdel bob", "ln -s /tmp/x /etc/cron.d/evil",
                "ln -sf /tmp/x /etc/systemd/system/evil.service",
                "kill -9 1", "killall nginx"):
        assert _risk(cmd) in ("dangerous", "sensitive", "hardline"), cmd
    assert _risk("ln -s /tmp/x /tmp/y") == "safe"
    assert _risk("id bob") == "safe"


def test_relative_xdg_ignored(monkeypatch, tmp_path):
    from src.common.platform_dirs import user_data_base

    monkeypatch.setenv("HOME", str(tmp_path))
    for value in ("relative/path", "~/xdg", "./x", "../x"):
        monkeypatch.setenv("XDG_DATA_HOME", value)
        assert user_data_base() == tmp_path / ".local" / "share", value
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert user_data_base() == tmp_path / "xdg"
