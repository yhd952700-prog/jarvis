# INVITE-CHECK-E 2026-12-28

邀请残留新形状核查（invite a/b/c/d 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威：角色委托 `company_space.roles.parse_space_role`，影子折叠委托
`principal_names`，过期戳委托 `expiry_value`，不另立副本。24 家嘲讽常开到变态真狠。

## 真缺陷与修复

1. **邀请角色精确判定**：`invite_role_or_raise` 只认原文，` Owner `/`OWNER`/
   全角/ZWSP/PUA 拼写全被拒，与其它 Space 角色面影子折叠口径分裂（role-check-d
   线索）。现委托 `parse_space_role`，存规范角色；存量影子角色行
   `invite_row_clean` 同口径规范化，不再读无效。
2. **存量行戳一致性**：`used_at` 早于 `created_at` 照读有效；created→expires
   160 天窗口照读有效（create 上限 ttl_days 90）。现窗口封顶 90 天+300 秒 skew，
   used_at 须在 created..expires 内。
3. **一次性码影子拼写**：全角/同形字出示码哈希与发码不同、永不匹配；自由文本
   （空格/标点/`straße` ß 扩张）照哈希成码。现影子折叠后只认发码字符集
   （大写字母数字组+连字符），casefold 扩张拒绝。
4. **prefix 垃圾默认**：`code_prefix_or_default` 把垃圾 default（dict 等）原样
   返回骑进生成码。现 default 同判定，垃圾回 `LH`。
5. **激活过期戳填充**：`activation_expires_or_none` 把填充空格的戳原样写进
   存量记录。现存去填充形。
6. **垃圾 digest 行遮 legacy**：a2a `_find_invite` 中 digest 键垃圾行使同 token
   的有效 legacy 明文键行永不迁移/核销。现 legacy 迁移覆盖垃圾 digest 行。

## 验证

守卫 `tests/test_invite_check_e_20261228.py` 先红 7 后绿 7；窄回归 invite
a/b/c/d/e 28 passed；totp guards + space-roles b04 共 10 passed / 1 红
（b04 全树角色字面量扫描红在基线既有 `gateway/spaces.py` 等他人文件，非本批，
`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留与部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
影子/填充邀请角色今后规范化接受；窗口超 90 天或 used_at 越界存量行今后读无效；
全角/同形字一次性码今后匹配发码，非码字符集文本今后不哈希。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号邀请。
