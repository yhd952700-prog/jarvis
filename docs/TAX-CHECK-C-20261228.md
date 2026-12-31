# TAX-CHECK-C 2026-12-28

税务核查续批 c：残留影子/一致性形状（首批孤儿/不平/期间/多币种已判定不重做）。

## 真缺陷与修复
1. 存量影子 space_id（全角/NBSP/填充）是第二 Space，税表静默报零。现存量 space 走 `space_id_or_none` 规范一身份（add/list/post 全面），垃圾 space 永不匹配判定查询。
2. 存量影子日期（全角数字/填充）原样字符串比较被期间静默丢弃。现 `list_entries` 规范日期再比较/排序/回显。
3. 存量跨币种分录数值平衡照样汇总干净，违反入账面一分录一币种。现税表面逐行核币种：垃圾币种（含资产腿）拒、跨币种拒。
4. secret/填充/纯标点科目名经 raw fallback key 骑进税表输出。现分录科目名走 `account_name_or_none`，坏名拒汇总且错误信息不回显原名。
5. 全角币种 `ＵＳＤ` 读垃圾拒汇总。现币种唯一权威 `currency_code_or_none` NFKC 规范读真值，exact str + 有界。

## 验证
守卫 `tests/test_tax_check_c_20261228.py` 先红 5 后绿 6 passed；窄回归 tax 首批+ledger 首批/g+currency/locale sweep 共 32 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/部署注意
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。影子 space/date/币种今后规范为一身份；跨币种/坏名/垃圾币种存量分录税表拒汇总待人工清理。金额下划线/指数等无歧义形式维持首批口径未动。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账本。
