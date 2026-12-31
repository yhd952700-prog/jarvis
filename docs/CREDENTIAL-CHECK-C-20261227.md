# CREDENTIAL-CHECK-C 20261227

范围：凭据残留面——技能扫描 provider-key 提升
（`skills_guard_credentials` code_views/raise_provider_key_reads）、
终端凭证文件登记（`credential_files` clear/register）、
`credential_value` exact 形状残留。credential 首批/b、vault/auth/
key/secret/oauth/token 已判定面未重做。探针只临时目录先实证，
守卫先红 6 后绿 7。判定扩唯一权威 `src/common/credential_value.py`
（env_read_literal_names/scan_lines_or_none），SBOM 修改说明同轮更新。

## 真缺陷与修复

1. **provider-key 拼写绕过提升**：`getenv("OPENAI_"+"API_KEY")`、
   隐式拼接、括号、三引号、`key=` 关键字、`\x4f` 转义、
   environ.get/subscript 拼接形只读 medium（技能自己的 Key），
   不提升 high。现第一参数字面表达式全判定（拼接/括号/三引号/
   关键字/转义解码），默认值里的 provider 名不误升、自己的
   Key 不误升。
2. **提升面垃圾崩/回绕**：finding line=0/-1 回绕到别的行、
   999 崩扫描、mask 垃圾崩、findings 裸串崩。现行号/行表判定，
   判不了的 secret 读 fail-closed 提升 high，垃圾 mask 不证明
   在注释/字符串内；垃圾容器不崩不编造。
3. **code_views 裸串逐字拆**：lines="abc" 读三行、容器行崩。
   现 scan_lines_or_none 判定，垃圾读 None 回落原文扫描。
4. **clear 垃圾清全表**：`clear_credential_files(0/False/None)`
   清掉所有 Space 登记。现只有 exact "" 清全部，垃圾 no-op，
   指定 Space 只清该 Space。
5. **登记不规范/目录冒充**：`./a.key` 与 `a.key` 双登记、
   workspace 是文件照登记、登记目录本身照收。现路径规范化
   一文件一条目，workspace 文件/目标目录拒绝。
6. **credential_value exact 残留**：evil int 子类比较钩子让
   iterations=10^12 过关、evil bytes 盐、代理字符主体/口令/
   保险库名照收、JSON NaN/Infinity 照收、evil PathLike 崩且
   回吐、evil-eq SID 冒充空、evil float 超时。现全 exact 类型
   判定，代理字符拒绝，非有限 JSON 常量拒绝。

## 验证

守卫 `tests/test_credential_check_c_20261227.py` 先红 6 后绿
**7 passed**；窄回归守卫+credential 首批/b+terminal authority+
terminal 首批+threat **45 passed**（`--noconftest` 高载标注，
终态以 CI 为准）；skill scan gate 8 passed/3 红为稀疏树缺
skills/.github 文件既有环境。ruff F,E9 与 premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真技能包。
