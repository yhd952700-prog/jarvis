# MICROSOFT-CHECK 20261226

范围：Microsoft 残留面——Teams 会议链接提取与会后整理存储
（gateway/meetings）。Copilot 订阅 pending_official、Teams 聊天
渠道、钓鱼 microsoft 品牌、Outlook MSG、OneDrive 桌面路径为
既有覆盖/无写面，未重做。探针先实证。

真缺陷与修复（新唯一权威 src/common/microsoft_value.py，
备注判定仍委托 note_value）：
1. 容器 location/description 被 f-string repr 后抽链接（token
   字段同骑）；现只认真字符串，容器/数字/字节读空。
2. Teams 链接尾标点 `).` 骑行进 meeting_url；现清洗尾标点，
   evil 后缀/userinfo 仿冒仍不命中。
3. WrapupStore.save 容器 event/title/account 崩 sqlite 绑定，
   裸串 decisions、dict follow_ups、裸串 task_ids、容器条目
   （含 token）照存照出；现写面判定拒绝、follow_ups 白名单。
4. get 容器 id 崩；存量坏行（dict decisions、裸串 follow_ups、
   容器 task_ids 条目）原样出库；现读面清洗，bot_attended 恒 False。
5. WrapupStore 路径容器/数字 TypeError 裸崩；现 ValueError 判定。

验证：守卫先红 5 后绿 5；回归 dual meeting_link 等 15 passed
（--noconftest 高载标注）；test_v11_meeting_notes 6 红为干净树
既有（stash 实证，非本批）；ruff F,E9 净。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真 Teams 账号
（Hughes 安装后自己接通）。
