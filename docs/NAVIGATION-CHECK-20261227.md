# NAVIGATION-CHECK 20261227 导航核查

范围：桌面浏览器导航残留面（computer guard check_url/check_page_state、
DesktopController.browser_navigate、service dispatch、browser adapter、
fake 后端页面形状）+ 知识分类面包屑；chat-check-c chat-nav 适配/verdict、
open-check、browser-check 已判定面未重做，探针只临时目录先实证全中。
判定唯一权威 `src/common/navigation_value.py`，exact 类型钩子不跑。

## 真缺陷与修复
1. **任意 scheme 照导航成功**：check_url 只查 captcha，
   `javascript:`/`file:`/`data:`、带凭据 URL、控制字符、九千字
   全过，fake 后端读 verified 成功。现只认有界 http(s)+主机+
   无凭据；adapter 同判定，注入假 session 也拦；invalid_url
   不再 safety 暂停桌面（captcha 仍暂停）。
2. **合法重定向误判失败**：请求无尾斜杠、落地带尾斜杠即
   verification failed 并暂停。现尾斜杠/默认端口/大小写等价匹配。
3. **垃圾状态 secret 骑行**：容器 url/title 进错误/audit/暂停
   原因；evil dict page_state 崩且 secret 外抛；dispatch
   `str()` 容器 url repr 进 controller。现状态判定、中性
   "url mismatch"、audit 只见判定 URL、dispatch exact-or-empty。
4. **面包屑环/垃圾行**：父环重复 20 名、缺 name 崩、容器名
   secret 骑行、十万字名、unhashable parent/id 崩、垃圾
   categories/行崩。现环停不重复、垃圾行 fail-closed 空、
   垃圾 parent 断链保留已判名。
5. fake 后端篡改页面崩/容器 title 骑行。现页面/title/text/
   elements 全判定。

## 验证
守卫先红 6 后绿 6 passed；窄回归守卫+computer guards 14 passed
（`--noconftest` 高载标注，终态以 CI 为准）；backends unify
1 红 stash 对照同红（automation gate 稀疏环境）；ruff/premerge
见 journal。注：首个 worktree 被他线共用重置丢失改动，换
brief worktree 重做，claim worktree 未记录为根因。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真浏览器导航。
