# INSTALLER-CHECK 2026-12-27

安装残留面核查：签名（installer_signing）、版本注入
（inject_installer_version）、交付树卫生门（verify_payload_clean）。
install 首批（技能包安装）、packaging-check（构建清单/发布门）、
notice/license/supply/sbom 已判定面未重做。探针只临时目录先实证全中。
判定唯一权威新增 `src/common/installer_value.py`（纯标准库）。

## 真缺陷与修复

1. **PS1 盖章注入**：rebuild/packaging head、built_at 未判定直填
   双引号字面量，`x"; Remove-Item …` 破串成安装代码。现 head 只认
   7–64 位 hex、built_at 只认真实日期。
2. **版本注入 NSIS**：多行/重复 APP_VERSION 照读首行，多行值注入
   `!exec`。现恰一处且形态 `x.y.z` 才认，inject_nsi 同判定。
3. **升级信任锚**：带凭据/fragment 的 manifest URL、空 host、
   非 32 字节公钥照盖章。现公钥须 canonical base64 32 字节，
   URL 须 https 真 host 无凭据无 fragment。
4. **备份根**：`D:\..`、`C:\Windows\System32`、`%PATH%` 照收。
   现拒 `.`/`..` 段、系统目录首段、`%`。
5. **注入覆盖源文件**：`--out-dir` 指向仓库根/installer 直接覆写
   源 PS1/NSI，违「只写 staging 副本」。现输出与源同路径或为
   符号链接一律拒绝。
6. **签名输出覆写私钥**：out=key 照签覆写私钥；out 符号链接跟随。
   现 out 与 exe/cert/key 任一同路径或为链接拒绝。
7. **失败删预存文件**：签名失败 unlink 预存 out；错误回吐无界
   （10 万字）。现只删本轮新建，输出有界 4000 字。
8. **TSA 凭据骑行**：`https://u:p@…` 进命令与记录。现 TSA 须
   无凭据 http(s) 真 host；env 垃圾形状中性 SigningError 不崩不回吐。
9. **验签子串假 ok**：输出含 ok 子串（如 ok-ish FAILED）照过。
   现只认整行 `Signature verification: ok`。
10. **卫生门大小写盲**（Windows 目标）：`DATA/`、`Auth_Secrets.json`、
    `config/DEVELOPMENT.YAML` 全放行；`.env.local`、`id_rsa` 不在表；
    符号链接/特殊文件（FIFO）放行；密钥扫描整文件读、读失败读干净。
    现全大小写不敏感、凭据名/后缀扩表、链接/特殊文件报脏、
    扫描 8MB 有界且失败/超限 fail-closed。
11. **剪枝清单照信**：`enabled="false"` 真值、paths 裸串逐字、
    modules 裸串、重复键、无界读。现 exact 形状+严格 JSON+有界，
    垃圾报损坏。
12. **许可证门指错目录**：`parents[1]/licenses`（仓库根，不存在）
    使许可证核查从不运行。现指 `packaging/licenses`；必备/许可证
    文件须真实非空非链接。

## 验证

守卫先红 6 后绿 6；窄回归守卫+inject+signing+payload-exclusion
24 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机安装/真证书签名、真账号。
