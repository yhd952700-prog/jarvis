# WINDOWS-CHECK 2026-12-26

范围：Windows 残留面 `src/automation/windows_observer.py`
（可注入 Win32 观察器）+ `src/computer/backends/windows.py`
（定位载荷/BGRA/白名单/键鼠输入面）；hotkey-check、
install/uninstall-check、windows 生命周期/就绪只读对账、
dual acl/window-icon TS 核已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/windows_value.py`，
文本/旗标/整数/边界判定委托 `action_value`）：
1. `available="false"` 真值读成可用、垃圾 scope 崩 `.value`、
   `include_elements="false"` 照读元素、负/bool 前台句柄照建
   窗口。现只有真 True 可用、scope 枚举判定、元素只认真
   True、句柄只认正整数。
2. 句柄/子控件裸串逐字拆成假窗口/假元素，垃圾句柄崩
   `int()`，float/bool 截断成事实。现列表形状判定，垃圾项
   丢弃并计 read_errors，裸串明确失败/不支持。
3. 容器标题/类名/进程字段 `str()` repr 骑行（绕过 contracts
   读面清洗、token 字段照出），bool pid/control_id 变 1，
   `visible/enabled="false"` 读 True。现读面清洗为空/未知，
   旗标只认真 True。
4. 2 元 rect 崩全屏解包，float/bool rect 截断。现四元真整数
   判定，垃圾 bounds=None + fullscreen_error 如实标注。
5. 定位面：float bounds 截断、爆炸属性崩、容器
   control_type/automation_id repr 骑行、`offscreen="false"`
   读 True 且垃圾 offscreen 可成点击目标、裸串 children
   计 3 个假元素、bool index 与 1 全等。现严格判定，
   offscreen 只有真 False 才可定位，None 子控件不计数
   （既有口径）。
6. BGRA bool/float 尺寸、str raw 崩/照编；键鼠面
   `button="middle"`/容器静默变左键点击，坐标 float/bool
   截断，裸串 keys 逐字拆，代理字符 key_text 中途崩。
   现平台调用前判定 ValueError，按钮只认 left/right。
7. 注入 `allowed_apps` 垃圾 spec 照存、任意 exe 路径绕过
   「只按名」白名单承诺。现构造判定：裸 `*.exe` 名或固定
   空 exe（默认浏览器），标签真文本。

验证：守卫先红 7 后绿 7；回归 observation/backends-unify/
screen-locate/vision-ocr 54 passed 1 skipped
（`--noconftest` 高载标注，CI 终态为准）；ruff F,E9 净；
premerge-gate 见 journal。

残留：存量坏行不回写（删数据待 Hughes 批）；PyWin32Backend
真实 API 转换面在观察器判定之后，不另判。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机
（Win11/UAC/DPI/IME/UIA 真二进制，满分验收项不变）。
