# KEY-CHECK-B 20261227

范围：身份注册表签名密钥残留面（integrity_key 自举/读文件/登记表补签、
persistence 签名/验签、gateway 自举门）；key-check 20261226（API key
过期/撤销/轮换）、auth-check-b、os_keyring/vault 已判定面未重做，探针先实证。

真缺陷与修复（判定唯一权威 `src/common/key_value.py`）：
1. 弱密钥照用：env/旧明文文件 `x` 直接作 HMAC 签名密钥并迁移固化。
   现至少 16 字符单行有界，弱 env 忽略并警告、弱文件按 undecryptable
   改名保留后生成强密钥；persistence 弱密钥不签不验、gateway 弱 env
   不再短路自举。
2. 巨密钥照收：20 万字旧文件原样返回。现文件 1MiB 有界、密钥 512 字封顶。
3. 容器路径崩且回吐：data_dir/registry_path/read 路径传 dict 崩
   TypeError/AttributeError。现路径判定，data_dir 垃圾中性 OSError
   零回吐，registry 垃圾忽略，读面垃圾读 missing。
4. 登记表重复键静默丢行：`{"humans":[...],"humans":[...]}` 后者覆盖
   前者，补签重写会永久丢行。现重复键整表拒绝不修改；登记表 16MiB 有界。
5. 容器 integrity 标签：`str()` 真值跳过补签且计入已签名。现标签三态
   absent/tagged/invalid，invalid 不补签不洗白、计入已签名警告面。
6. 原子写临时文件可预测名 + O_TRUNC 跟随符号链接，预埋链接可覆盖
   任意可写文件。现随机名 O_EXCL，与密钥文件写同口径。

验证：守卫先红 6 后绿 7 passed（`--noconftest` 高载标注，终态 CI 为准）；
hc11 脚本门为稀疏树缺 scripts/ 既有环境未验；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows DPAPI 真机、真账号。
