# PROFILE-CHECK 2026-12-26 档案核查登记

接续 profile-sweep 登记残留（shape/model_id/group_id 内部
store 仍 str() 化）。判定扩入既有唯一权威
`src/common/profile_value.py`：`AVATAR_SHAPES` 13 形状词表
（网关第二份复制删除、改 import 同一权威）、
`REGISTRY_CAPS`（shape 32 / model_id 128 / group_id 64 /
department 100 / fallback_model_id 128 / provider_id 128 /
company_id 128 / space_id 128 / parent_agent_id 128，网关
cap 同口径）单行判定、system_prompt 多行 8000、
pinned/hidden 只认真 bool 或 int 0/1、order_index 真整数
有界。直写面（create/update）非法拒绝
RegistryFieldError 不建半成品/原值不变；同步/迁移/读面
坏值读空/关/0 不拖垮整批。`_registry_text` str() 化
helper 删除。

## 真缺陷与修复（探针实证）
1. shape list 存 repr、未知形状内部面照收（网关词表只在
   网关面，store/同步/迁移无闸）。现形状必须在词表内
   或未设。
2. model_id/group_id/department/fallback/provider/company/
   space list/bool/换行/超界 str() 化落盘（如 provider
   True 存 "True"、department list 存 repr）。现同走权威。
3. system_prompt 内部面无界（20000 字落盘进上下文）。
   现 8000 cap、控制字符拒绝，合法多行保留。
4. pinned/hidden="false" bool() 读成置顶/隐藏。现直写
   拒绝、同步/读面只认规范 True/1。
5. order_index 垃圾字符串崩 create 与同步整批。现直写
   拒绝、同步/迁移/读面读 0。

## 已查安全未重做
档案文本八字段（profile-sweep）、mood、avatar_id 家族
判定、memory_scope、parent 上级校验、advanced_config。

## 登记残留
- avatar_url 服务端写面（上传接口）与迁移 str() 化未动。
- 存量坏行不回写清洗，读面已清洗。
- routines/tools 容器面归既有面未并入。

验证：新测先红（权威缺失）后绿；`--noconftest` 主机
高载如实标注，终态以 CI 为准。
