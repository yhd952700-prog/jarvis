# RISK-CHECK-C 20261228

Terminal command-risk residual c (risk-check contract verdict,
risk-check-b terminal wrappers/uploads, threat, kernel risk
already judged, not redone). Probe first (temp only), all hit:
1. Sudo wrapper residuals read safe: busybox/toybox, env -u FOO
   (flag-with-value), ionice/flock/watch/time/chroot/nsenter,
   assignment prefix FOO=bar sudo, quoted 'sudo', backslash
   spellings \sudo / s\udo. Now sensitive; busybox ls / env -u
   FOO ls / echo sudo stay safe.
2. Credential reads read safe outside ~/.(ssh|aws|gnupg):
   absolute homes /home/<user>/.ssh, /root/.aws, ~/.kube,
   ~/.docker, ~/.netrc/.pgpass/.npmrc/.pypirc/.git-credentials,
   ~/.config/gcloud|gh, /etc/shadow, .envrc. Now sensitive;
   ordinary project/config paths stay safe.
3. External publish/send residuals read safe: docker push,
   npm/pnpm/yarn publish, twine upload, hg push, aws s3 / gsutil
   / rclone upload direction, nc/ncat raw send. Now sensitive;
   pull/install/download direction stays safe.
4. Tampered CommandAssessment shadow text rode as_dict
   (newline/NUL description, secret-shaped description). Now
   judged via sole authority terminal_value.assessment_text
   (exact str, no control/bidi/surrogate, secret shape delegates
   session_value); normal descriptions preserved.
Guard tests/test_risk_check_c_20261228.py red 4 -> green 4.
Narrow regression --noconftest (high load, CI terminal
unverified): risk a/b/c + terminal a/b/c + terminal authority
54 passed, kernel risk classification 2 red AUDIT_DB_PATH env,
18 passed with temp AUDIT_DB_PATH isolation.
Stock bad rows not rewritten/deleted. Unverified: CI, full
conftest, resident old tree, Windows, real terminal/account.
