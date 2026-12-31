# PRINCIPAL-CHECK 2026-12-26 主体核查

范围：principal/actor/subject 判定面——principal 归一/写面判定、
账号创建、Space 成员、可见性主体集。owner-check 已覆盖 human/
decider/owner principal/approvers/渠道 sender，role-sweep 已覆盖
协作/Space 角色规范化，不重做。Casbin principal: 前缀+双判、
shadow-migrate 影子拼写分类已查安全未重做。

## 真缺陷与修复（判定仍归唯一权威 src/common/principal_names.py）

1. **normalize_principal str() 化**：list 变 repr principal
   `"['alice']"`、True 变 `"True"`、123 与 `"123"` 碰撞，各写面
   （company add_member、legacy space 成员）原样落库。现非字符串
   归一为空串；写面走新 `principal_or_none`（字符串 only、human:
   拼写归一、role: 保留名拒绝、128 字界、单行拒控制/格式/孤立
   代理字符）。owner_value 的 owner 判定改委托同一权威，重复的
   单行判定与字界常量删除。
2. **NFC/NFD 影子账号**：同一视觉名两种编码是两个 principal。
   现 normalize_principal NFC 折叠，写读同口径。
3. **账号创建无判定**：create_identity 只拒非字符串/空，换行/
   双向控制/十万字/role: 名可铸身份；register_root/self-service/
   create_member 同。现四面同走 principal_or_none 拒绝。
4. **legacy Space 无主/保留名 owner**：create_space 空 owner 建
   无主空间（owner 成员为空串）、role:admin 落库成 owner；
   add_member role:owner 可入。现 owner/成员严格判定拒绝；
   迁移回填坏 principal 计数跳过不拖垮整批。
5. **可见性主体集裸字符串逐字拆**：get_space/list_spaces 传
   principals="alice" 按字符集判定——owner 为 "a" 的空间对任何
   含 a 的字符串可见，alice 本人反而不可见。现
   `principals_or_empty`：裸字符串是一个 principal，集合只收
   合法条目，其余读空 fail-closed。

## 验证

新测 tests/test_principal_check_20261226.py 先红（权威缺失）后绿；
回归见 journal（--noconftest 主机高载，终态以 CI 为准）。

## 登记残留

- 存量 NFD/超长/换行 principal 行不回写清洗：读面 normalize 后
  与存量键可能对不上（fail-closed 不可见），清理属数据批待 Hughes。
- principal 大小写敏感为既有口径未改。
- actor/subject 令牌面（policy sub、审批 actor）仍归既有归一，
  本批只收紧写面与可见集。

## 续批 b（actor/decider 残留面）

1. **垃圾 approver 照决**：decider_allowed 只 normalize，
   `role:admin`/换行/双向控制/超长 approver 可决定审批并落
   decided_by。现严格 principal_or_none，垃圾永不决定。
2. **approval/host decided_by 原样**：` human:hughes ` 等拼写
   原样落盘审计。现两面先归一 canonical，垃圾留 pending。
3. **可见集 dict 键成主体**：principals_or_empty({"alice":1})
   读出 alice。现 dict/bytes 读空 fail-closed。
4. **idle_lock 容器 sub str() 化**：list sub 变 repr 主体。
   现 principal_or_none，垃圾读空。

验证：守卫先红 4 后绿 4（--noconftest 高载，CI 终态）；
principal sweep 3 红为父提交既有（stash 对照同红）。
