# AVATAR-CHECK-C 2026-12-27 头像核查续批 c 登记

范围：头像/吉祥物残留 exact/secret/无界形状，判定归唯一
权威 `src/common/mascot_value.py`。首批 avatar-check
20261226、b 批双引擎适配信封、mascot-check 20261227
（payload/detail 密钥、evil 映射、verdict 形状）、
profile-check-c avatar 路径已判定面未重做，探针只临时
目录先实证全中。

## 真缺陷与修复
1. evil 子类造形：str 子类 `strip()` 把垃圾造 `admin`
   id，int/float 子类造 seq/epoch/applied，list 子类
   `__iter__` 造 collaborators，payload evil str 照收。
   现全 exact 类型，钩子永不运行。
2. secret/隐形文本骑行：secret 形 id/detail/payload 值
   （无辜键下）/persist 路径原样进存储与呈现，bidi/
   软连字符 detail 照过。现 secret 形委托
   `session_value.secret_shaped_text` 拒绝/读空，隐形
   格式字符（Cf/Zl/Zp/软连字符/CGJ/ALM/变体选择符）
   拒绝，ZWJ/ZWNJ 合法用法保留。
3. 垃圾 cap 崩/扩宽：`cap="x"` 裸崩、天文 cap 扩宽、
   兆字节填充 strip 无界扫描。现 cap exact 判定
   1..100000、原始长度先判。
4. 无界形状：payload 共享 DAG 指数展开（探针挂死）、
   detail 20 万键整表扫描。现 payload 节点+字符双
   预算、detail 扫描封顶 1000 键共享预算。
5. verdict/meta 崩与冒充：detail_keys 不可哈希条目
   裸崩 TypeError、secret icon 照收、evil static/state
   冒充；meta_seq 阿拉伯数字静默解析。现 exact 判定、
   secret 拒绝、meta 只认 ASCII 数字。

验证：守卫 `tests/test_avatar_check_c_20261227.py`
先红 5 后绿 5；窄回归守卫+avatar 首批/b+mascot
20261227+dual avatar 两套 29 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗/拒绝不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。如实未验：
CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
