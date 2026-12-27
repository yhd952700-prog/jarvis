# LINUX-CHECK 2026-12-26

Scope: Linux residual surfaces not covered by terminal-check /
shell-check (terminal body, detection pattern body), apple-check
(AppleScript), keyring-check (Secret Service), install/uninstall
checks: Linux admin-verb risk classification, XDG platform dirs,
autostart/shortcut Linux honesty. Probe first.

## True defects fixed
1. System package-manager uninstalls read safe while npm/pip/brew
   uninstalls were gated: apt/apt-get remove|purge|autoremove,
   dnf/yum remove|erase, zypper remove, apk del, snap remove,
   flatpak uninstall, dpkg -r/-P/--remove/--purge, pacman -R*.
   Installs/updates/listings stay ungated (existing philosophy).
2. Service/session admin bypasses read safe: `service x stop|restart`
   (systemctl twin), loginctl terminate/kill/power verbs, raw
   dbus-send/busctl systemd Manager StartUnit/StopUnit/...,
   journalctl --vacuum/--rotate (log deletion), crontab -r.
3. Firewall/network/kernel state changes read safe: iptables
   -F/-A/-D/-I/-P/-X, nft flush/add/delete, ufw
   disable/allow/deny/delete/reset, firewall-cmd --add/--remove/
   --reload, mount/umount, modprobe/rmmod/insmod, sysctl -w and
   key=value writes, swapoff/mkswap, ip link down / addr|route|rule
   changes, nmcli connection down/delete/modify, setenforce 0,
   aa-disable, semanage permissive, setcap. Read-only listings
   (iptables -L, ip addr show, sysctl read, bare mount, lsmod,
   ufw status) stay safe.
4. Account admin gaps: groupadd/groupmod/groupdel/userdel now join
   passwd/useradd/usermod/visudo in sensitive account administration.
   `ln -s x /etc/cron.d/evil` (cron/systemd persistence pointer into
   system config) gated; linking out of /etc stays safe.
   kill -9 1 and plain killall gated (pkill -9 already was).
5. Relative XDG_DATA_HOME was adopted verbatim by older platformdirs
   (4.2.0 measured: `relative/path`, `~/xdg` returned as-is), so the
   data base drifted with cwd, contradicting the module doc, the XDG
   spec, and the existing equivalence test expectation.
   `user_data_base()` now refuses non-absolute results and falls back
   to ~/.local/share; absolute XDG still honored.

## Verified unchanged
- systemctl status/start, journalctl read, crontab -l, loginctl
  list-sessions, apt/dnf/pacman installs stay safe.
- autostart/desktop_shortcut on Linux: supported=False honestly,
  no fake registration (Windows-only surfaces, Hughes installs and
  connects real accounts himself).

Guard: tests/test_linux_check_20261226.py red 4 -> green 5;
regression apple+terminal+platformdirs equivalence 24 passed total
with guard, shell-check 5 passed (--noconftest high load labelled,
CI terminal authoritative); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree, real
Linux desktop session/systemd host beyond this VM's classification
probes.
