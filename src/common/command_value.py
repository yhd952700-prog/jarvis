"""Command-string judgement: single authority (command-check).

The terminal risk face (``src/computer/terminal/risk.py``) and the
host-command danger face (``src/ai/host_command/danger.py``) used
to carry separate pattern tables, and they disagreed: Windows
escalation / log-clearing / ACL seizure flagged by the host face
read safe in the terminal assessment, sudo in a subshell / brace
group / command substitution / backticks / shell keyword position
read safe, curl attached upload flags (``-Ffile=@x``) read safe
while a plain ``curl -f`` download read sensitive, and credential
extraction commands, several credential files and publish tools
read safe.  All command-string patterns live here now; both faces
delegate.  This is string-layer judgement only -- encoded or
child-generated commands remain out of scope by design.
"""
from __future__ import annotations

import re
from typing import Optional

# ---------------------------------------------------------------- sudo
_WRAPPER_ARG = (r"(?:-\S+(?:\s+(?!-\S)\S+)?|\d+(?:\.\d+)?[smhd]?|"
                r"[A-Za-z_]\w*=\S*|/\S*|\.{1,2}/\S*)")
# Command position: start, separator, subshell/brace/negation/
# backtick, command substitution, or a shell keyword introducing a
# command.  A bare space is NOT command position (``echo sudo``
# and ``grep sudo file`` stay safe).
_COMMAND_POSITION = (
    r"(?:^|[\n;&|({`!]\s*|\)\s*|\$\(\s*"
    r"|(?:^|[\n;&|({]\s*)(?:if|while|until|then|do|else|elif|coproc)\s+)")
_ASSIGNMENT = r"[A-Za-z_]\w*=(?:'[^']*'|\"[^\"]*\"|\S*)\s+"
_SUDO_RE = re.compile(
    _COMMAND_POSITION
    + r"(?:" + _ASSIGNMENT + r")*"
    + r"(?:(?:\S+/)?(?:env|command|exec|xargs|timeout|nice|nohup|eval|"
      r"stdbuf|setsid|busybox|toybox|ionice|flock|watch|time|chroot|"
      r"nsenter)(?:\s+" + _WRAPPER_ARG + r")*\s+)*"
    + r"['\"\\]?(?:\S+/)?(?:s\\?u\\?d\\?o|d\\?o\\?a\\?s|"
      r"p\\?k\\?e\\?x\\?e\\?c)['\"`]?(?:\s|$|[;&|)}`])",
    re.IGNORECASE)
_SUDO_STDIN_RE = re.compile(
    r"\bsudo\b[^;&|\n]*\s-\w*S\b|--stdin\b", re.IGNORECASE)


def sudo_present(text: str) -> bool:
    return _SUDO_RE.search(text) is not None


def sudo_reads_stdin(text: str) -> bool:
    return _SUDO_STDIN_RE.search(text) is not None


# ------------------------------------------------- host escalation/danger
# Program name in command position for the host face: bare name,
# quoted, path-prefixed, after a bracket/call operator or backtick.
_PROG = r"(?:^|[\s;&|(\x22'`])(?:[^\s;&|()\x22'`]*[\\/])?"

#: Escalation features: hit means DENY, whatever the mode.
ESCALATION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("runas", re.compile(r"(?i)" + _PROG + r"runas(\.exe)?(\s|[\x22'`]|$)")),
    ("start-process-runas", re.compile(
        r"(?i)start-process[^\r\n]*?-verb\s*[:=]?\s*[\x22']?runas\b")),
    ("sc-service-change", re.compile(
        r"(?i)" + _PROG + r"sc(\.exe)?[\x22']?\s+(create|config|delete)\b")),
    ("new-service", re.compile(r"(?i)\bnew-service\b")),
    ("set-service", re.compile(r"(?i)\bset-service\b")),
    ("reg-hklm", re.compile(
        r"(?i)" + _PROG + r"reg(\.exe)?[\x22']?\s+(add|delete|import)\b[^\r\n]*hklm")),
    ("register-scheduled-task", re.compile(r"(?i)\bregister-scheduledtask\b")),
    ("schtasks-create", re.compile(
        r"(?i)" + _PROG + r"schtasks(\.exe)?[\x22']?\s+/create\b")),
    ("sudo", re.compile(
        r"(?i)" + _PROG + r"(sudo|gsudo|doas)(\.exe)?(\s|[\x22'`]|$)")),
    ("psexec-system", re.compile(
        r"(?i)" + _PROG + r"psexec(\.exe)?[\x22']?\b[^\r\n]*\s-s\b")),
    ("net-account-change", re.compile(
        r"(?i)" + _PROG + r"net(\.exe)?[\x22']?\s+(user|localgroup)\b"
        r"[^\r\n]*\s/(add|delete)\b")),
    ("registry-hklm-property", re.compile(
        r"(?i)\b(set|new|remove)-itemproperty\b[^\r\n]*"
        r"(hklm:|hkey_local_machine)")),
)

#: Danger features: one confirmation in full mode.
DANGER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("format", re.compile(
        r"(?i)" + _PROG + r"format(\.exe|\.com)?[\x22']?\b"
        r"(?:\s+/[a-z]+(?::[^\s]+)?)*\s+[a-z]:")),
    ("diskpart", re.compile(r"(?i)\bdiskpart(\.exe)?\b")),
    ("bcdedit", re.compile(r"(?i)\bbcdedit(\.exe)?\b")),
    ("disk-cmdlet", re.compile(
        r"(?i)\b(format-volume|clear-disk|remove-partition"
        r"|initialize-disk)\b")),
    ("del-recursive", re.compile(
        r"(?i)" + _PROG + r"(del|erase)(\.exe)?[\x22']?\b"
        r"[^\r\n]*(\s/s\b|\s/f\b|\s/q\b)")),
    ("remove-item-alias-recursive", re.compile(
        r"(?i)" + _PROG + r"ri\b[^\r\n]*-(recurse|force|rec|fo|r)\b")),
    ("rmdir-recursive", re.compile(
        r"(?i)" + _PROG + r"(rmdir|rd)(\.exe)?[\x22']?\b[^\r\n]*\s/s\b")),
    ("remove-item-recursive", re.compile(
        r"(?i)\bremove-item\b[^\r\n]*-(recurse|force|rec|fo|r)\b")),
    ("rm-recursive-force", re.compile(
        r"(?i)" + _PROG + r"rm\s+(?:"
        r"-[a-z]*r[a-z]*f[a-z]*|-[a-z]*f[a-z]*r[a-z]*"
        r"|-[a-z]*r[a-z]*\s+-[a-z]*f[a-z]*"
        r"|-[a-z]*f[a-z]*\s+-[a-z]*r[a-z]*"
        r"|--recursive\b[^\r\n]*--force\b"
        r"|--force\b[^\r\n]*--recursive\b"
        r"|-[a-z]*r[a-z]*\s+--force\b"
        r"|-[a-z]*f[a-z]*\s+--recursive\b"
        r"|--recursive\b\s+-[a-z]*f[a-z]*"
        r"|--force\b\s+-[a-z]*r[a-z]*)")),
    ("shutdown", re.compile(
        r"(?i)" + _PROG + r"shutdown(\.exe)?[\x22']?\s+(/s|/r|/p|/g|-s|-r)\b")),
    ("restart-computer", re.compile(r"(?i)\brestart-computer\b")),
    ("stop-computer", re.compile(r"(?i)\bstop-computer\b")),
    ("vssadmin-delete", re.compile(
        r"(?i)" + _PROG + r"vssadmin(\.exe)?[\x22']?\s+delete\b")),
    ("wbadmin-delete", re.compile(
        r"(?i)" + _PROG + r"wbadmin(\.exe)?[\x22']?\s+delete\b")),
    ("raw-device-wipe", re.compile(
        r"(?i)" + _PROG + r"(shred|wipefs|blkdiscard)(\.exe)?[\x22']?\b"
        r"[^\r\n]*/dev/(sd|nvme|hd|mmcblk|vd|xvd)[a-z0-9]*")),
    ("cipher-wipe", re.compile(
        r"(?i)" + _PROG + r"cipher(\.exe)?[\x22']?\s+/w\b")),
    ("wevtutil-clear", re.compile(
        r"(?i)" + _PROG + r"wevtutil(\.exe)?[\x22']?\s+(cl|clear-log)\b")),
    ("clear-eventlog", re.compile(r"(?i)\bclear-eventlog\b")),
    ("takeown", re.compile(r"(?i)" + _PROG + r"takeown(\.exe)?\b")),
    ("icacls-grant", re.compile(
        r"(?i)" + _PROG + r"icacls(\.exe)?[\x22']?\b[^\r\n]*\s/grant\b")),
    ("taskkill-critical", re.compile(
        r"(?i)" + _PROG + r"taskkill(\.exe)?[\x22']?\b[^\r\n]*"
        r"\b(lsass|csrss|winlogon|smss|services|wininit)\.exe\b")),
)


def escalation_name(text: str) -> Optional[str]:
    return next((name for name, pattern in ESCALATION_PATTERNS
                 if pattern.search(text)), None)


def danger_name(text: str) -> Optional[str]:
    return next((name for name, pattern in DANGER_PATTERNS
                 if pattern.search(text)), None)


# ------------------------------------------------------------- sensitive
_HOME = r"(?:~|\$home|\$\{home\}|/home/[^/\s'\"]+|/root)"
_SENSITIVE_RES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bgit\b[^;&|\n]*\bpush\b", re.IGNORECASE),
     "git push (external publish)"),
    # curl/wget upload: short flags are case-sensitive (-f is a
    # download fail flag, -F is form upload) and values may be
    # attached (-Ffile=@x, -Tfile, -dfoo); explicit write methods
    # count even without a body flag.
    (re.compile(r"\b(?:curl|wget)\b[^;&|\n]*"
                r"(?:\s-[a-zA-Z]*[dFT]|\s-[a-zA-Z]*X\s*(?:POST|PUT|PATCH|DELETE)\b"
                r"|--request[=\s]+(?:POST|PUT|PATCH|DELETE)\b"
                r"|--method[=\s]+(?:POST|PUT|PATCH|DELETE)\b"
                r"|--data|--form|--upload-file|--json"
                r"|--post-data|--post-file|--body-data|--body-file)"),
     "upload via curl/wget (external send)"),
    (re.compile(r"\b(?:scp|rsync|sftp)\b[^;&|\n]*\s(?:\S+@)?[\w][\w.-]*:",
                re.IGNORECASE),
     "remote file transfer (external send)"),
    (re.compile(r"\bsftp\b[^;&|\n]*\s(?:\S+@)?[\w][\w.-]*"
                r"(?:\s*(?:$|[;&|])|\s+-)", re.IGNORECASE),
     "remote file transfer (external send)"),
    (re.compile(r"\bgh\s+gist\s+create\b|"
                r"\bgit\s+send-email\b", re.IGNORECASE),
     "external publish/send"),
    (re.compile(r"\bngrok\s+(?:http|tcp|tls|tunnel)\b|"
                r"\bcloudflared\s+tunnel\b", re.IGNORECASE),
     "public tunnel exposure (external send)"),
    (re.compile(r"\b(?:gh|glab)\b[^;&|\n]*\b(?:release|pr\s+merge|"
                r"api\b[^;&|\n]*-X\s*(?:POST|PUT|PATCH|DELETE))",
                re.IGNORECASE),
     "remote repository write (external publish)"),
    # Credential files: home-relative, $HOME and absolute homes
    # spell the same files.
    (re.compile(_HOME + r"/\.(?:ssh|aws|gnupg|kube|docker|azure|"
                r"terraform\.d)(?:/|\s|$|['\"])|"
                + _HOME + r"/\.(?:netrc|pgpass|npmrc|pypirc|"
                r"git-credentials|vault-token)\b|"
                + _HOME + r"/\.config/(?:gcloud|gh|docker|containers|"
                r"google-chrome|chromium)(?:/|\s|$|['\"])|"
                + _HOME + r"/\.config/git/credentials\b|"
                + _HOME + r"/\.local/share/keyrings(?:/|\s|$|['\"])|"
                + _HOME + r"/\.(?:password-store)(?:/|\s|$|['\"])|"
                + _HOME + r"/Library/Keychains(?:/|\s|$|['\"])|"
                + _HOME + r"/\.(?:bash|zsh|python)_history\b|"
                + _HOME + r"/\.mozilla/[^\s'\"]*/(?:logins\.json|key4\.db)\b|"
                r"/proc/(?:\d+|self)/environ\b|"
                + _HOME + r"/\.cargo/credentials(?:\.toml)?\b|"
                + _HOME + r"/\.composer/auth\.json\b|"
                r"/etc/shadow\b|"
                r"\bid_(?:rsa|ed25519|ecdsa|dsa)\b|"
                r"(?:^|[\s'\"=])\.env(?:rc|\.[\w-]+)?(?:\s|$|['\"])",
                re.IGNORECASE),
     "credential/secret file access"),
    # Credential extraction commands: printing a live token is the
    # same access as reading the file that holds it.
    (re.compile(r"\bgh\s+auth\s+token\b|"
                r"\bgcloud\s+auth\s+print-\S+|"
                r"\baws\s+configure\s+get\b|"
                r"\baz\s+account\s+get-access-token\b|"
                r"\bkubectl\b[^;&|\n]*\bget\s+secrets?\b|"
                r"\bsecurity\s+find-\S*-password\b|"
                r"\bcmdkey\b[^;&|\n]*/list\b|"
                r"\bpass\s+(?:show|insert|edit|generate)\b|"
                r"\bop\s+read\s+op://|"
                r"\bgpg\b[^;&|\n]*--export-secret-keys\b|"
                r"\bvault\s+(?:kv\s+get|read)\b|"
                r"\bsecurity\s+dump-keychain\b|"
                r"\bsecret-tool\s+(?:lookup|search)\b|"
                r"\bkwallet-query\b|"
                r"\bnpm\s+config\s+get\b[^;&|\n]*auth_?token|"
                r"\b(?:echo|printf|printenv)\b[^;&|\n]*"
                r"\$\{?\w*(?:SECRET|TOKEN|PASSWORD|PASSWD|API_?KEY|"
                r"CREDENTIAL)\w*\}?|"
                r"\bprintenv\s+\w*(?:SECRET|TOKEN|PASSWORD|PASSWD|"
                r"API_?KEY|CREDENTIAL)\w*\b",
                re.IGNORECASE),
     "credential/secret extraction"),
    (re.compile(r"\b(?:docker\s+push|podman\s+push|buildah\s+push|"
                r"(?:npm|pnpm|yarn|cargo|poetry|uv|flit)\s+publish|"
                r"twine\s+upload|hg\s+push|gem\s+push|"
                r"dotnet\s+nuget\s+push|helm\s+push)\b",
                re.IGNORECASE),
     "external publish"),
    (re.compile(r"\baws\b[^;&|\n]*\bs3\b[^;&|\n]*\b(?:cp|mv|sync)\b"
                r"\s+(?!s3://)\S+[^;&|\n]*\ss3://", re.IGNORECASE),
     "cloud upload (external send)"),
    (re.compile(r"\bgsutil\b[^;&|\n]*\b(?:cp|mv|rsync)\b"
                r"\s+(?!gs://)\S+[^;&|\n]*\sgs://", re.IGNORECASE),
     "cloud upload (external send)"),
    (re.compile(r"\brclone\b[^;&|\n]*\b(?:copy|sync|move)\b"
                r"\s+\S+[^;&|\n]*\s[\w][\w-]*:(?:\S*)\s*(?:$|[;&|])",
                re.IGNORECASE),
     "cloud upload (external send)"),
    (re.compile(r"\b(?:nc|ncat|netcat)\b[^;&|\n]*"
                r"(?:--send-only|<\s*\S+)|"
                r"\|\s*(?:nc|ncat|netcat)\b(?!\s+-[a-zA-Z]*l)",
                re.IGNORECASE),
     "raw socket send (external send)"),
    (re.compile(r"\baz\s+storage\s+blob\s+upload\b|"
                r"\bgcloud\s+storage\s+(?:cp|mv|rsync)\b[^;&|\n]*gs://|"
                r"\bazcopy\s+copy\b[^;&|\n]*https://", re.IGNORECASE),
     "cloud upload (external send)"),
    (re.compile(r"\b(?:docker|podman)\s+(?:run|create)\b[^;&|\n]*"
                r"(?:--privileged(?:=true)?\b|"
                r"--cap-add[=\s]+(?:SYS_ADMIN|ALL)\b|"
                r"(?:-v|--volume)[=\s]+/:/|--mount\b[^;&|\n]*"
                r"(?:source|src)=/[,\\s])|"
                r"\bkubectl\s+exec\b", re.IGNORECASE),
     "privileged container / remote exec"),
    (re.compile(r"\b(?:mail|mailx|sendmail|msmtp|mutt)\b[^;&|\n]*"
                r"(?:\S+@\S+|<\s*\S+)", re.IGNORECASE),
     "mail send (external send)"),
    (re.compile(r"\b(?:passwd|chpasswd|htpasswd|useradd|usermod|"
                r"userdel|groupadd|groupmod|groupdel|visudo)\b",
                re.IGNORECASE),
     "account/privilege administration"),
    # Windows escalation / log-clearing / ACL seizure: the host
    # danger face flags these; the terminal face must not read
    # them safe (one judgement, both faces).
    (re.compile(r"\bwevtutil(\.exe)?\s+(cl|clear-log)\b|"
                r"\bclear-eventlog\b", re.IGNORECASE),
     "event log clearing"),
    (re.compile(r"\btakeown(\.exe)?\b|"
                r"\bicacls(\.exe)?\b[^\r\n]*\s/grant\b|"
                r"\bchown\s+-[a-zA-Z]*R\b", re.IGNORECASE),
     "ownership/ACL seizure"),
)


def sensitive_description(text: str) -> Optional[str]:
    """Sensitive-class description, or None (always-ask class)."""
    # Sudo/doas have their own command-position judgement above;
    # the host table's space-prefixed sudo row would flag
    # ``echo sudo`` here, so it is excluded from this face.
    if escalation_name(text) not in (None, "sudo"):
        return "privilege escalation / account administration"
    for pattern, desc in _SENSITIVE_RES:
        if pattern.search(text):
            return desc
    return None


# ------------------------------------------------------- hard-deny tier
# gstack careful HIGH tier (MIT, garrytan/gstack audit 2026-12-29):
# denied, not asked -- recursive delete of root/home/system or
# personal credential dirs, force-push to the default branch, disk
# wipe.  Jarvis danger layer only asked for these.  Scratch and
# project deletes stay ask-tier; --force-with-lease is never HIGH.


_CATASTROPHE_TARGET = (
    r"(?:/|/\*|~|~/\*|\$home|\$\{home\}"
    r"|/(?:etc|usr|var|home|root|boot|bin|sbin|lib|sys|proc)(?:/\*)?"
    r"|(?:~|\$home|\$\{home\})/\.(?:ssh|aws|gnupg)(?:/\*)?)")
_HARD_DENY_RES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("rm-root-home-system", re.compile(
        _COMMAND_POSITION
        + r"(?:sudo\s+)?(?:\S+/)?rm\s+"
        + r"(?=(?:[^;&|\n]*\s)?(?:-[a-z]*r|--recursive\b))"
        + r"[^;&|\n]*?(?:\s|=)['\"]?" + _CATASTROPHE_TARGET
        + r"['\"]?(?:\s|$|[;&|)])",
        re.IGNORECASE)),
    ("disk-wipe", re.compile(
        _COMMAND_POSITION
        + r"(?:sudo\s+)?(?:(?:\S+/)?dd\b[^;&|\n]*\bof=/dev/"
        + r"(?:sd|nvme|hd|mmcblk|vd|xvd)[a-z0-9]*"
        + r"|(?:\S+/)?mkfs(?:\.[a-z0-9]+)?\b[^;&|\n]*/dev/\S+)",
        re.IGNORECASE)),
)


def hard_deny_name(text: object) -> Optional[str]:
    """HIGH-tier name: denied outright, never merely asked.

    Non-string/garbage reads None (no fabricated denial); the
    ask-tier danger/sensitive layers still judge the string.
    """
    if not isinstance(text, str) or not text.strip():
        return None
    for name, pattern in _HARD_DENY_RES:
        if pattern.search(text):
            return name
    # Force-push to main/master: --force-with-lease never HIGH.
    scrubbed = re.sub(r"--force-with-lease(?:=\S+)?", " ", text,
                      flags=re.IGNORECASE)
    if (re.search(r"\bgit\b[^;&|\n]*\bpush\b", scrubbed, re.IGNORECASE)
            and re.search(r"(?:\s--force\b|\s-[a-z]*f[a-z]*\b)",
                          scrubbed, re.IGNORECASE)
            and re.search(r"(?:\s|:)(?:main|master)(?:\s|$|[;&|])",
                          scrubbed, re.IGNORECASE)):
        return "force-push-default"
    return None
