# ROLE-SWEEP 2026-12-26 角色判定扫查登记

新唯一权威 `src/common/role_value.py`：Bot 协作角色
（chief/lead/member）strip+casefold 规范化，退役
observer 归一 member，非字符串/未知词无效不 str() 化；
显式角色为准，is_chief 是派生旗标——只有无角色的
旧配置可凭真布尔 is_chief:true 声明 chief，字符串/
数字旗标绝不授予。Space 角色解析归既有词表权威
`src/company_space/roles.py:parse_space_role` 同口径。

## 真缺陷与修复
1. is_chief 假值旗标授予 chief：`_is_chief_config` 用
   bool() 读旗标，成员带 `is_chief:"false"`（或 1/"yes"）
   即被判总负责人，可拿 chief 专属头像 jarvis-family-00。
   现显式 member/lead 角色压过一切旗标，旗标只认旧
   配置的真布尔 True。
2. 角色大小写口径分裂：validate 只 strip 不 casefold，
   "Chief" 创建被拒、存量行读回整份配置降级默认
   member；网关 _bot_role/_default_first_lead 原样比较，
   " Chief " 既不参与 chief 交接降级也不算首位 chief。
   现各面同走 role_value 规范化。
3. 草稿确认垃圾角色静默忽略：confirm 的
   collaboration_role 非法时不报错、按未指定处理，
   首位员工默认 chief 把垃圾角色洗成总负责人。现显式
   非法角色 422；草稿暂存面同走规范化（" Chief "
   存 chief，observer 存 member）。
4. avatar chief 判定 identity 非 dict 时崩（list
   identity .get AttributeError）；现走权威不崩、
   读非 chief。
5. Space 角色写面不规范化：add_member/set_member_role/
   旧兼容面 add_member 只 strip，" Owner "/"ADMIN"
   被拒，与其他角色面口径不一致。现 parse_space_role
   规范化后落库；resolve_space_context 的
   required_roles 同规范化，全非法时保留原词表
   fail-closed，绝不因规范化变空放行任意成员。

## 已查安全未重做
Space membership 角色列 CHECK 约束 + Casbin 双判交集
fail-closed、owner 授予/移除/降级守卫、最后 owner
不可删、role: 前缀 principal 保留名拒绝；文件 viewer
角色源自 membership 行精确值；团队队员角色
strip+lower 后查表、manager 不接派活；审批自批拒绝
与机主例外（self-approve 批）；情绪分诊 subject_kind
规范化（emotion 批）。shape/model_id/group_id 内部
store str() 化仍属枚举/id 面残留，未在本批归一。

## 登记残留
- 存量 advanced_config 坏角色行读面降级默认配置
  （既有口径），下次保存按新规则校验，不回写清洗。
- 协作角色无中文别名口径（CEO/负责人等只作展示
  文案），枚举化属产品决策。
- 账号级 admin claim 与团队/计划角色是不同词表，
  未并入本权威。

验证：新测先红（权威缺失）后绿 5；`--noconftest`
主机高载如实标注，终态以 CI 为准。
