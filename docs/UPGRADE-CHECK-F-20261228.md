# UPGRADE-CHECK 续批 f（2026-12-28）

范围：自升级 policy/paths/preflight/rescue 残留面。upgrade a–e、
state-check、gate/rollback 已判定面未重做。探针只临时目录先实证。
判定归唯一权威 `src/common/upgrade_value.py`（新增
judged_exact_int/judged_lock_files/clean_package_refusal/
judged_cmd_path/parse_bounded_json/read_bounded_json_file），
secret 形状委托 session_value，known-good 委托 rollback_value，
不另立副本。24 家嘲讽常开到他们嘲我们变态真狠；本批还账点：
批准旗标换个拼写、目标目录换个链接、救援包换个哈希就能绕。

## 真缺陷与修复
1. Policy 直构垃圾照读配置：auto_upgrade_enabled="false" 真值、
   require_boss_approval="false" 非真 False、bool/float/字符串整数
   过 validate 或崩 TypeError、lock_files 穿越/绝对/CON/ADS/重复
   影子/无界照收、package_refusal secret 原样进 to_dict。现旗标
   fail-closed 归一（auto 只认真 True、批准只认真 False 才免），
   validate 精确整数/目录/refusal 判定，to_dict 清洗不回吐 secret。
2. load_policy 重复键后写胜（require_boss_approval true->false）、
   无界读、符号链接 policy.json 跟随、refusal secret 骑行、目录
   引号换行照收。现有界（256KiB）拒符号链接读、重复键拒绝、
   中性错误、目录走 cmd 路径判定、refusal 清洗后落 Policy。
3. assert_safe_test_target 不解析符号链接：测试根下链接指向线上
   目录照放行（安装写穿到线上）；ADS 冒号/尾点/cmd 破坏字符
   （引号/%）照登记。现 realpath 解析后判定、大小写折叠比较
   （Windows 语义）、影子拼写拒绝。
4. rescue 不验哈希先写 .cmd：known-good 哈希不符/为空、容器
   installer repr、非 dict 崩、install_dir 引号换行/% 注入命令
   行、known-good.json 手拼 JSON（引号/反斜杠即坏）、launch
   任意文件。现 judged_known_good + 哈希先验后写（不过零落盘）、
   cmd 路径判定、符号链接目标/文件拒绝、json.dumps 正规写、
   launch 只认 Rescue-Jarvis.cmd 真文件。
5. preflight 垃圾崩/回吐：容器 installer/repo TypeError、str
   目录 .anchor 崩、安装包路径原文（含 secret 形）进问题清单。
   现参数先判定、垃圾只读中性问题、问题清单有界清洗不回吐。

## 验证
守卫 tests/test_upgrade_check_f_guards.py 先红 5 后绿 5；
窄回归 upgrade a–f 守卫 34 passed（--noconftest 高载标注，
扩 sparse sidecar 后全绿，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：垃圾 policy/重复键/符号链接
policy.json 今后拒绝；链接到线上的目标目录拒绝；哈希不符的
known-good 不再生成救援启动器。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真升级/真救援执行。
