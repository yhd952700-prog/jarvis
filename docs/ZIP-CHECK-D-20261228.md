# ZIP-CHECK-D 20261228

范围：压缩残留新形状；zip 首批/b、archive a–h 已判定面未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/zip_value.py`（label 委托 archive 判定、成员计划与
可读头判定在此），wake/diagnostics 只接线，不另立副本。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：label 变体
第二身份、解压祖先冲突半截落盘、加密/未知压缩崩自检、影子
manifest/summary 与敏感成员名绕过。

## 真缺陷与修复
1. **label 变体/包裹第二身份**：`alice•bob`/`alice·bob`/
   `alice│bob`/`《alice》`/`【alice】`/`〖alice〗` 照作备份
   label 与裸名并存，成员面早已拒绝。现 label 委托
   `archive_relpath_or_none` 同判；Alice Smith、password
   manager notes、token count 5、modern • calm 散文保留。
2. **解压祖先冲突半截落盘**：`a` 文件旁 `a/b.txt`（zip 与
   tar 同）计划校验全过、写到一半 FileExists/IsADirectory
   原样崩、已写文件留在盘上。现 `member_plan_or_none` 整包
   计划判定：重复与文件祖先冲突写前拒绝，显式目录祖先
   `a/`+`a/b.txt` 合法保留。
3. **加密/未知压缩成员**：加密 flag 与未知 method 成员在
   `verify_bundle` 读时 RuntimeError/NotImplementedError
   原样崩，wake 解压同形半截。现 wake 写前
   `zip_member_readable` 头判定拒绝（加密/不支持 method），
   verify 读失败记「成员无法读取」违规不崩，损坏成员同。
4. **影子身份绕自检**：全角 `ｍanifest.json` 读无 manifest，
   缺 SUMMARY 静默通过；全角 SUMMARY 反报缺少；全角
   `ｐａｓｓｗｏｒｄ.txt` 与 `pass word.txt`/`api key.txt`
   敏感名躲过 token 扫描。现 manifest/summary/diagnosis
   身份、后缀与敏感 token 全按规范化 member key 判定，
   token 分隔符 squash 同判。

## 验证
守卫 `tests/test_zip_check_d_20261228.py` 先红（新权威缺失
收集错误）后绿 **5 passed**；窄回归 zip 三批+archive
b/d/h **35 passed**、diagnostics-check **6 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：变体/包裹备份名今后拒绝，
祖先冲突包整包拒绝不落盘，加密/未知压缩成员读违规。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真模型下载/真账号。
