# PROFILE-SWEEP 2026-12-26 档案判定扫查登记

新唯一权威 `src/common/profile_value.py`：Bot 档案文本
字段（name 64 / job 200 / personality 500 / idea 500 /
direction 500 / gender 20 / color 32 / accessory 64，
网关 cap 同口径）单行判定，非字符串/超界/换行制表
控制字符/孤立代理/双向格式字符拒绝不截断，None/空白
读未设。同步/迁移面坏行读空不拖垮整批（迁移名字坏
读「未命名 Bot」）；提示词面存量坏行单行化+封顶。
mood_value 单行判定改走同一权威，重复逻辑删除。

## 真缺陷与修复
1. 创建面无 unsafe 闸：网关 patch 面清洗档案字段，
   create 只靠 pydantic max_length（且只 name/sentence/
   brief 过 unsafe 闸），NUL/换行性格可落库。现 store
   创建先过权威（RegistryFieldError invalid_<field>，
   网关转 422），在头像 TS 判定之前拒绝、不建半成品。
2. 内部 store str() 化无界：create/update 对 list
   性格存 repr、超长无界落盘（mood 扫查登记残留）。
   现两面同走权威拒绝，合法值去空白；update 拒绝时
   原值不变。
3. 同步/迁移整行 verbatim：对端/快照坏档案（换行、
   list、超长）原样落库。现 profile_or_empty 宽容清
   坏值读未设，合法值去空白，不拖垮同步/迁移整批。
4. 提示词伪造行：名字/职责/性格/想法/方向直拼
   system prompt，换行值可伪造【系统】行、存量超长
   无界进上下文。现 chat 提示词面走 profile_for_prompt
   单行化+各字段封顶（心情同面既有）。

## 已查安全未重做
网关 BotCreate/BotPatch 各字段 max_length、patch 面
_clean_optional_text unsafe 闸、name normalize、shape
枚举闸、备份表 bots 全列带档案字段；system_prompt
是机主自写多行提示词、model_id/group_id 是 id 面，
各有其面未并入档案判定。

## 登记残留
- shape/model_id/group_id 内部 store 仍 str() 化，
  属枚举/id 面未在本批归一。
- 存量坏档案行不回写清洗，读面/提示词面已防伪造，
  下次编辑/同步时清掉。
- 档案字段无枚举口径（自由标签），枚举化属产品决策；
  性格多行长文现按单行拒绝，长文走 system_prompt/记忆。

验证：新测先红（权威缺失）后绿；`--noconftest`
主机高载如实标注，终态以 CI 为准。
