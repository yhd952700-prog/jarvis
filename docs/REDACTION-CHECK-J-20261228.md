# REDACTION-CHECK-J 20261228

REDACTION_VERSION 30 -> 31. Deployment: rescan old logs at v31.

Probe-proven (temp dirs, fake values) three-face leaks
(redact_text / leak_violations / leak_scan.scan_text):

1. Variant-separator credential labels: magic•link, magic/link,
   magic密link, invite•code, invite⁄code, reset•code, api•key,
   access•token, client•secret, verification•code (incl. numeric).
2. Leet/wrapped labels: p@ssword, p4ssword, passw0rd, s3cret, t0ken,
   [password], «password», (password), password•, password。,
   magic_link•.
3. Command forms: aws configure set aws_secret_access_key /
   aws_session_token <value> (space value), az login -p/--password,
   htpasswd -nb/-bn (no file segment; old -b rule ate the wrong
   token), openssl passwd -apr1/-6 positional (flag segment was
   masked first, password remained).

Fix: sole authority src/common/redaction.py evasion view folds
known credential labels (variant/non-ASCII separators, leet,
wrappers, trailing variant dots) to canonical form only before an
assignment separator; command patterns added. leak_scan.py carries
the independent mirrored fold + rules (by design, second opinion).
Benign preserved: password manager, token count, magic link
instructions, api key rotation policy, az login --help,
aws configure set region, htpasswd -n user, openssl passwd -help.

Guard tests/test_redaction_check_j_20261228.py red 5 -> green 5.
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine, real
accounts. Residual: bare mnemonic wordlist, bare 0x64hex.
