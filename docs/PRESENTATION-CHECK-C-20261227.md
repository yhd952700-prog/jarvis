# presentation-check-c 20261227

范围：forecast presentation 残留隐形/影子、垃圾
cap/default 与 verdict 一致性形状。presentation 首批/b、
metrics a-e、mascot/avatar 已判定面未重做，TS 判定核心
未动，探针只临时目录先实证全中。判定仍归唯一权威
`src/common/metrics_value.py`。

真缺陷与修复：

1. label 隐形影子身份：Zl/Zp 行段分隔、CGJ、变体
   选择符、tag、非字符与纯组合标记名照进 exposition，
   NFD/NBSP 拼写是两个影子身份，secret/bidi default
   本身骑行。现全拒绝折入中性桶，NFC+Zs 规范化，
   ZWNJ/ZWJ 合法人名保留，垃圾 default 读 unknown
   （空 default 保留）；groups 规范化去重。
2. refill/name/text 垃圾参数：`cap="x"` 裸崩、天文 cap
   扩宽、secret/容器 default 原样返回、secret/bidi
   text 照过。现 cap exact 有界判定（垃圾读 2000），
   default 须判定标识符否则读 object，text secret/
   隐形读空（emoji 变体选择符保留），Zl/Zp/CGJ/
   非字符拒绝、NFC 规范化。rows 错误名同判定。
3. verdict 不对账：interval projected 与 projected
   列表不一致照收，basis/note 任意编造文本照呈现，
   0-sample unavailable 与额外篡改键照过。现 exact
   发射键集，basis/note 为核心 sample 绑定精确文本，
   unavailable 须 sample>=4 且 note 后缀为判定标识符，
   interval projected 逐项对账（NaN 同位合法）。
4. decimal 非规范形：`0.5000`/`01.5`/`1e2` 等非
   roundDecimal 输出照收。现规范形判定（尾零剥离、
   无指数/前导零，confidence 4 位、其余 6 位）。

验证：守卫先红 4 后绿 4 passed；窄回归守卫 +
presentation 首批/b 15 passed、dual forecast
presentation 5 passed（`--noconftest` 高载标注，终态
以 CI 为准）；旧 fixture 同步真形状（basis/note/
decimal/键集），断言只加强；ruff F,E9 净；tests
零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号。
