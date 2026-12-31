# CATALOG-CHECK-B 20261226 目录写面核查续

判定扩入既有唯一权威 `src/common/catalog_value.py`
（`flag_or_none` 写旗标只认真 bool/0/1、`timeout_or_none`
真有限数、`preset_row_or_none` 预设行判定）；catalog-check
已覆盖的模型/能力/技能目录读面、router-check 聊天链目录
口径、厂商预设 TS 判定均未重做。本批补 catalog-check 登记
残留：模型配置写面（create/update payload 判定）。

真缺陷与修复（探针先实证）：
1. 模型配置写面假值开闸：`enabled="false"` 创建/更新照样
   启用，`is_default="false"` 更新走设默认路径。现写旗标
   只认真 bool/0/1，垃圾 400 拒绝零写入。
2. 形状垃圾 repr 落库/崩面：name/model/owner 为 list 时
   创建把 `['evil']` 原样落库、更新 AttributeError 崩；
   换行名、500 字模型名照收。现 name≤64/model≤128/
   owner≤64 单行判定，容器永不 str() 化。
3. base_url 写面只查前缀：`https://user:pass@host`（内嵌
   凭据）、`https://` 无主机、带空格地址照落库。现走
   `base_url_or_none`：http(s)+主机+无凭据+无空白控制。
   网关 SSRF/https 判定不变，本批是 store 纵深。
4. timeout 写面强转：`True` 读 1 秒、`"30"` 静默强转。
   现只认真有限数 1–600。
5. 自定义预设存量/迁移：insert 把 list id str() 化、
   label list 崩 sqlite 绑定；存量坏行（label 空、
   `javascript:` 端点）原样进预设 payload；旧 JSON 迁移
   把所有值 str() 化成 repr。现 insert 判定拒绝（ValueError）、
   读面坏行跳过、迁移坏行跳过。
6. Model Hub bool 写面同病：模型 `enabled="false"`、
   provider `is_mock="false"`、账号
   `credential_present="false"` 及 update bool 列全读真。
   现统一 `enabled_or_false`。

验证：守卫 `tests/test_catalog_check_b_guards.py` 先红
（权威缺失）后绿；回归见 journal（`--noconftest` 高载
如实标注，终态以 CI 为准）。

登记残留：存量坏行读面跳过不回写清洗（删数据待 Hughes
批）；存量坏 base_url/name 行更新时须先改回合法值才放行
（fail-closed）；connect-apps 应用目录本体未重做。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复、
真模型/真厂商预设注册。
