# METADATA-CHECK-B 20261227

范围：技能 metadata/raw_frontmatter 残留 exact/secret/无界
形状；首批（secret 键剥离、非 JSON、别名、keep）未重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/metadata_value.py`，secret 形委托
`session_value.secret_shaped_text`，严格 JSON 副本委托
`log_value.judged_jsonable`。

真缺陷与修复：
1. 良性键下 secret 形值、secret 形键名明文落盘。现值读
   None、键整条丢弃，append/set 的 secret 形 key 拒绝。
2. bidi/surrogate/控制符文本骑行，surrogate 使 utf-8
   编码裸崩。现不安全文本读 None（换行/制表保留）。
3. evil str/int 子类钩子造 key/keep，evil dict __iter__
   参与 updates 判定。现 key/keep exact 类型，updates 只读
   存储键。
4. 每节点有界但总量无界（25MB 一条 metadata），共享 DAG
   在 judged 副本里指数展开。现总量字符 131072/节点
   16384 预算，输入出现次数超预算整读 {}、updates 拒绝。
5. set_metadata 合并逐批增长键数（320 键读回剩 64）假
   成功；append keep=1000 读回剩 200。现合并超 64 键或
   超预算整拒，append 按预算淘汰最旧行，items 上限与
   keep 同为 1000，追加即读回一致。

验证：守卫 tests/test_metadata_check_b_20261227.py 先红
（ImportError+探针）后绿 6 passed；窄回归守卫+
skills_surface+skill_library_s3+dual skill_library
26 passed / 21 红为稀疏树缺 go-engine/plugins 既有环境
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）；超预算存量 metadata
整读 {}。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号技能库。
