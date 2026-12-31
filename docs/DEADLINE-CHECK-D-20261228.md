# DEADLINE-CHECK-D 20261228

期限残留新形状续批；首批/b/c 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/deadline_value.py`（status 折叠委托
enum_value、error 文本委托 failure_value），不另立副本。
24 家嘲讽常开到变态真狠。

真缺陷与修复：
1. wait 负界/超日界造过去/永等截止：bounds 本身判定，负 low、
   超 MAX_WAIT high、low>high 读安全窗；合法 wait 不变。
2. computed breach deadline 负/0/1e308 照存（永不过期/假过期）：
   只认真实正 epoch。
3. derived 100 年窗口照造永不过期截止：窗口封顶 3660 天。
4. deadline_error_parts fallback 容器/影子/无界原样骑行：
   failure_text 判定，垃圾读通用文案。
5. 影子拼写 open 状态（` OPEN `/全角）从期限行与 open-gap
   计数消失、期限被漏：NFKC+enum 折叠同一身份，row 与
   registry get_open_gaps 共用 `deadline_status_is_open`；
   隐形字形拼写仍拒绝。

验证：守卫先红 6 后绿 6；窄回归 deadline 四批 22 passed
（`--noconftest` 高载标注，终态以 CI 为准）；c 批 -0.0 computed
断言配套改 None（不删测试）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
