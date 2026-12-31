# COMMAND-CHECK 2026-12-28

命令字符串判定收敛唯一权威 `src/common/command_value.py`；终端
risk 面与主机 danger 面委托，本地模式表副本删除。24 家嘲讽按
Hughes 令常开到变态真狠，本批还账点：括号里 sudo 照读安全、
curl 连写上传照读安全、凭证提取照读安全、Windows 提权两面不一致。

## 真缺陷（探针只临时目录先实证）

1. **sudo 命令位置拼写照读 safe**：`(sudo id)`、`{ sudo id; }`、
   `! sudo id`、`echo $(sudo id)`、反引号、`x=$(sudo id)`、
   `if/while/coproc sudo`、引号赋值 `FOO='a b' sudo id`、doas/pkexec
   同形。现命令位置锚（分隔符/子壳/括号/否定/反引号/命令替换/
   关键字）+ 引号赋值判定；`echo sudo`、`grep -r sudo .` 仍 safe。
2. **curl 连写上传照读 safe、下载反读 sensitive**：`-Ffile=@x`、
   `-Tfile`、`-dfoo`、`-X POST`、`--request DELETE`、
   `wget --method=DELETE` 照读 safe；`curl -f`（下载失败旗）反读
   sensitive。现短旗大小写敏感（-f≠-F）、连写值与显式写方法判定。
3. **凭证提取/文件照读 safe**：`gh auth token`、
   `gcloud auth print-access-token`、`aws configure get`、
   `az account get-access-token`、`kubectl get secret`、
   `security find-generic-password`、`cmdkey /list`、`pass show`、
   `op read op://`、`gpg --export-secret-keys`、`vault kv get`，
   及 `~/.azure`、`~/.vault-token`、`~/.cargo/credentials.toml`、
   `~/.terraform.d`、`~/.composer/auth.json`。现 sensitive。
4. **发布/邮件外发照读 safe**：cargo/poetry/uv publish、gem push、
   dotnet nuget push、podman/buildah push、helm push、
   `mail -s … a@example.com`、`sendmail … < file`。现 sensitive。
5. **Windows 面两判定分裂**：runas/sc create/schtasks /create/
   reg HKLM/net 账号增删在主机面是提权、终端面照读 safe；
   wevtutil 清日志、takeown、chown -R 终端面照读 safe；反引号
   sudo/doas 主机面照读普通。现同一权威两面同判（终端 sensitive
   恒问，主机提权拒绝；sudo 行不进终端 sensitive 以免 `echo sudo`
   误判，其命令位置判定单独归 sudo 面）。

## 验证

守卫 `tests/test_command_check_20261228.py` 先红 5 后绿 5；窄回归
risk 首批/b/c + danger + linux 20 passed、terminal 首批/b/c/e +
host c/d/e 36 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；
字符串层判定，编码/子进程生成命令不在此层（danger.py 既有口径）。
部署注意：上述命令今后恒问（终端）/拒绝（主机提权），`curl -f`
下载不再误问。如实未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
