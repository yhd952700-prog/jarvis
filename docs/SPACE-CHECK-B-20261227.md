# SPACE-CHECK-B 2026-12-27

范围：空间残留影子/隐形/一致性形状；space 首批、company-check、member/role/wall 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/space_value.py`（label 委托 catalog、principal 委托 principal_names、id 委托 member/record、路径段委托 path_value、墙委托 wall_value）。

## 真缺陷与修复
1. 影子身份分裂：全角/NFD 拼写是两个 Space/company/bot 身份，`role:`/`principal:`/`global_legacy`/`__unassigned__`、secret 形、CGJ/变体选择符/非字符、纯标点/纯组合标记照作 id，兆字节填充先 strip 扫描。现 NFKC 规范身份、保留/secret/隐形/无实质拒绝、原始长度先判；名称/部门组合标记拆分 secret 与纯标点同判。
2. evil 行面：evil dict get、evil role 钩子崩读面，影子重复键（NBSP 拼写）一行双身份。现 exact-str-key 视图、规范重复键整行拒绝、role/status exact 判定。
3. 一致性：未来 epoch 钉死行永鲜、-0.0 非规范、member/task 天文计数、office version/attempts 天文、updated 早于 created 照呈现。现未来读 0、-0.0 归一、计数/版本有界、updated 不早于 created。
4. office 布局 dict 面绕过严格 JSON 判定：secret/NaN/无界嵌套/evil 键照骑、返回别名可回填；secret template、bidi scene 照骑，影子 status 读 failed。现 dict 与 JSON 同判定（exact 类型、节点/字符/深度预算、有限数、secret/隐形拒绝、深拷贝），template/scene 标签判定，影子 status 读真值。
5. 文件映射：ADS 冒号段、Windows 保留名、尾点、bidi/CGJ、secret 段照作相对路径，manifest 影子重复双行、evil list 钩子崩、manifest JSON 无界先物化，影子 owner 照收、evil 空 owner/area 钩子崩。现段委托 path 权威、NFC/Zs 规范、manifest 规范去重首行胜且 exact 容器、JSON 长度先判、owner 规范相等、area 影子读真值；store 三面同判。
6. 同名影子绕过：存量 NBSP 公司名与新名不判重。现判重走判定标签 + NFKC casefold。

## 验证
守卫 `tests/test_space_check_b_20261227.py` 先红 6 后绿 6 passed；窄回归 space/company/member/wall 守卫 27 passed、company_office+company_space 11 passed（`--noconftest` 高载标注，终态以 CI 为准；converge 稀疏树缺 tests.auth_fixture 未收集如实）。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
