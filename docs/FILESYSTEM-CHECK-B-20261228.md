# Filesystem check b (2026-12-28)

Scope: FilesystemAdapter residual shapes. File a-c, path a-f,
filename/filetype, interface and actor-b judged faces not redone.
Probe temp-dir only, proven before fixing. Judgement stays with
the sole authority `src/common/interface_value.py`
(`judged_root` / `params_keys_ok` / `entry_name_judged`, secret
delegated to distill `secret_shaped`).

Defects fixed:
1. Public `root` tamper to None/wider unbound a bounded adapter
   and read outside; empty root fell back to the default
   workspace root; garbage roots crashed. Root is judged at
   construction and re-judged per use; garbage fails closed in
   resolve and authorize.
2. Reading a FIFO hung forever; read/list/write non-regular
   targets crashed with temp paths echoed. Read opens
   non-blocking and requires a regular file; list requires a
   directory; write refuses existing non-regular targets before
   side effects.
3. Overwriting reset file mode to umask (0600 secret and 0755
   script both became 0660). Existing mode is preserved on the
   temp file before atomic replace.
4. Stale-tmp cleanup deleted another writer's fresh in-flight
   temp. Only regular orphans older than one hour are removed.
5. List echoed secret-shaped entry names; now masked.
6. Shadow/extra params keys (`PATH` beside `path`) rode
   silently; exact key sets per face, whole request refused.

Verification: guard `tests/test_filesystem_check_b_20261228.py`
red first (FIFO hang, timeout) then 6 passed; narrow regression
interface + actor-b + world-interface safety + file-c 25 passed
(`--noconftest`, high load, CI is terminal); ruff F,E9 clean;
premerge script not in sparse tree, not run, stated honestly;
no tests deleted.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion with backup+list in a CI-green round). Deployment:
garbage/empty filesystem roots now refuse; write onto
symlink/FIFO/directory refuses; extra params keys refuse;
secret-shaped entry names list as `[redacted]`. Unverified: CI
terminal state, full conftest, resident old tree, Windows real
machine, real accounts.
