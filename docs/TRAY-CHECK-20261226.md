# TRAY-CHECK 20261226 托盘核查

范围：托盘五状态图标解析（tray_icons + TS 判定）、状态来源
（tray_state 快照/暂停意图/本机会话令牌/轮询）、菜单与气泡
（tray.py 文案/tooltip/notify/置灰）。打包必备与 ICO 合法性
icon-check/asset-check 已钉，本批未重做。

## 已查一致（未重做）
- 五状态 ICO 在位合法、包内优先于数据目录旧残留、override
  目录最高优先、占位圆点只写一次（TS tray.icons 唯一判定）。
- 状态优先级 error>waiting>working>idle、403 审批队列保持
  pending=None 不冒充无待确认、暂停期间新员工补暂停+点名、
  Explorer 重启 TaskbarCreated 重建、菜单零账号无登录项。

## 真缺陷与修复
新唯一权威 `src/common/tray_value.py`：托盘只写规范形状，
非规范值拒绝/读未知不转换（通用转换仍归 bool/count/duration
权威；4 秒轮询不为自有 API 形状付 IPC）。
1. 暂停意图 `{"paused": "false"}` 被 bool() 读成已暂停，
   写面 `"false"` 同样落盘成暂停。现只有真 JSON true 暂停，
   写面规范化、employees 垃圾读 None；暂停文件 >64K 不读。
2. 计数垃圾：employee_count=inf 崩快照、True/负数上菜单
   （「当前 -3 位」「已暂停 True 位」）、pending count=true
   读成 1 件待确认。现 count_or_none 严格判定，垃圾读未知
   不编数字；compute_state 同口径。
3. 快照接口失败静默空闲：employees/approvals 500 时 state
   仍 idle、error=None；employees 401 仍 authenticated。
   现任一接口失败（审批 403 除外）读 error 态，任一 401
   读 auth_expired 触发重取令牌。
4. agent 行：list id 被 str() 化发暂停请求、重复 id 重复
   暂停计数、status 大小写/空白变体（" Paused "）漏判
   已暂停重复发。现 id 判定+去重、status 规范化比较；
   新员工点名名单行清洗有界不崩气泡。
5. 本机会话令牌：list token 被 str() 化进 Authorization、
   换行 token 可注入头、expires_at=inf 永不过期。现 token
   有界无空白控制、过期时刻有限非负否则读 0；快照入口
   垃圾 token 读未认证不发请求。响应体读取封顶 2MB。
6. 状态名穿越：state="../../evil" 让 asset/placeholder/
   state_icon_path 走出图标目录读写。现状态名只收
   `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`，asset 读 None、
   placeholder/state_icon_path 拒绝；custom-state 合同不变。
7. 托盘文案/时长形状：tooltip list 崩构造、notify
   timeout=nan 崩 int()、菜单标签换行、置灰动作传字符串
   逐字拆、轮询 interval=nan 让轮询线程死、timeout=inf
   永挂。现文案单行有界、时长有限钳制回落默认。

## 验证
守卫 tests/test_tray_check_20261226.py 先红 10 后绿 10；
回归 tray_zero_account+five_b_wire+program_root 相关
26 passed、auto_login 托盘子集 8 passed（--noconftest
主机高载如实标注，终态以 CI 为准）；flake8 改动文件净。

## 登记残留
- 外部 override/占位 ICO 内容损坏（空文件/非 ICO）仍被
  is_file 命中，LoadImage 失败退系统图标，不退占位圆点；
  改命中口径须动 TS tray.icons 判定事实，另批。
- HICON 缓存换图时不 DestroyIcon（Windows 真机面，
  句柄由系统缓存回收口径未验）。
- 未验：Windows 真机托盘/气泡/Explorer 重启、CI 终态、
  常驻旧树未含本批。
