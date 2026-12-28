# PROVIDER-CHECK-I 20261228
供应商残留面续批 i；a-h 已判定面未重做。判定归唯一权威
`src/common/provider_value.py`（Windows 别名段委托 path_value，
数字主机委托 discovery_value）。探针只临时目录先实证全中，
守卫先红 7 后绿 7，窄回归 provider a-i 57 passed
（--noconftest 高载标注，终态以 CI 为准），ruff F,E9 净，
premerge 脚本不在树内未跑如实，tests 零删除。

真缺陷与修复：
1. 全角影子身份：ｏｐｅｎａｉ/ｇｐｔ-４ 是第二 provider/model，
   全角 timestamp/provider_type 读垃圾。现 _single_line NFKC
   一身份，café/llama3:8b/openai/gpt-4 保留。
2. 同形字/保留/纯标点身份：西里尔 оpenai、null/global_legacy/
   role:admin、!!!/--- 照作 provider/model。现 identity 面拒绝，
   自由文本普通词保留，单字 "?" 占位保留（h 守卫）。
3. 连写密钥键骑行：apikey/accesstoken/clientsecret/privatekey/
   api.key 在 kwargs/content block 照骑，capabilities api_key
   照骑。现 _secret_key 统一判定三面，author 保留。
4. -0.0 第二零：price/latency/kwargs/capabilities/block。现归一。
5. credential_ref Windows 别名段 CON/ADS/尾点照收、全角
   api_key 照收。现别名段委托 path_value 拒绝，key 须 ASCII。
6. base_url 大写 scheme/host+默认端口第二身份、全角主机、
   ../ 与 %2e%2e 穿越照收；database_url 坏主机照显。现规范
   一身份、穿越拒绝、DB 主机同判定。
7. evil allowed_roles set 子类迭代钩子崩判定。现 exact 容器。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮）。部署注意：全角身份今后规范为一身份，
保留/同形/纯标点身份拒绝，非 ASCII api_key 读空。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真供应商账号。
