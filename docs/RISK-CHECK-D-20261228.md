# RISK-CHECK-D 20261228

范围：命令风险残留新形状。risk 首批/b/c、command-check、shell/host/danger
已判定面未重做。探针只临时目录先实证全中（照读 safe），判定仍归唯一
权威 `src/common/command_value.py`，硬线裸设备归 detection patterns
既有硬线表。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. case 模式后 sudo/doas（`case x in *) sudo id;; esac`）照读 safe：
   `)` 现为命令位置；`echo sudo`/`grep sudo` 仍 safe。
2. 凭证库照读 safe：`~/.config/docker|containers|google-chrome|chromium`、
   `~/.config/git/credentials`、`~/.local/share/keyrings`、
   `~/.password-store`、`~/Library/Keychains`、shell 历史、
   Firefox `logins.json`/`key4.db`、`/proc/<pid>/environ`；
   `echo/printenv` 打印 secret/token/password/api-key 环境变量、
   `security dump-keychain`、`secret-tool lookup`、`kwallet-query`、
   `npm config get …authToken` 现 sensitive 恒问。
3. 外发/外露照读 safe：裸主机 `sftp user@host`、`gh gist create`、
   `git send-email`、`ngrok`/`cloudflared tunnel` 公开隧道、
   管道进 `nc`（监听 `-l` 除外）、`az storage blob upload`、
   `gcloud storage cp … gs://` 现 sensitive。
4. 特权容器照读 safe：`docker/podman run --privileged`、
   `--cap-add SYS_ADMIN|ALL`、根目录挂载 `-v /:/…`、
   `kubectl exec` 现 sensitive；普通 `docker run --rm`、
   `kubectl get pods` 仍 safe。
5. 裸设备擦除照读 safe：`shred/wipefs/blkdiscard /dev/sd*|nvme*…`
   现终端 hardline（与 dd/mkfs 同级），主机 danger 面同判
   `raw-device-wipe`；擦普通文件仍 safe。
6. `chpasswd`/`htpasswd` 照读 safe，现账号/特权管理 sensitive。

验证：守卫 `tests/test_risk_check_d_20261228.py` 先红 6 后绿 6；
窄回归 risk 首批/b/c/d + command + danger + terminal 首批/b/c/e
47 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：上述命令今后恒问/硬线拒绝，隧道与特权容器须 Hughes 批准。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
