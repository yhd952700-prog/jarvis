# GLOB-CHECK-C 2026-12-27

通配残留影子/隐形/一致性形状；首批 literal cleanup/KeyRing、b exact/secret/unbounded、path-check path_glob 已判定面未重做。判定仍归唯一权威 `src/common/path_value.py` + `src/common/path_glob.py`（wcmatch 原语），影子折叠委托 `principal_names.shadow_fold_text`，拆分 secret 委托 `audit_value._split_secret` + compact 同判；archive 的 filler/homoglyph 副本删除、委托 path_value。

## 真缺陷与修复
1. 全角影子身份分裂：全角 pattern/relpath/星号/斜杠、NBSP 段绕过受保护匹配读不保护。现 path_glob 两侧 NFKC 规范一身份、Zs 折空格走 Windows alias 判定。
2. 同形/填充/非字符：混排同形、盲文空白/Hangul 填充/对象替换、U+FDD0/U+FFFE、Khmer inherent 照骑 glob 文本读不保护。现拒绝（判定读保护）；纯非拉丁名/café/中文保留。
3. 分隔拆分 secret：`sk-|…`/`s.k.-…`/`sk_-…`/`sk- …` 照进 pattern/relpath/literal 清理名。现同判拒绝，良性 `docs/guide: intro` 保留。
4. literal 清理名影子：填充/非字符/同形名照建清理 pattern。现拒绝、调用方跳过清理 fail-closed。
5. `data/**` 不盖 `data` 本身：祖先语义不一致。现 `/**` 后缀同时匹配其根。

## 验证
守卫 `tests/test_glob_check_c_20261227.py` 先红 5 后绿 6 passed；窄回归 glob 三批+archive 两批+zip 两批+path 两批+separation+wcmatch 等价 104 passed / 1 红为 stash 基线同红（稀疏树环境，`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 restic。
