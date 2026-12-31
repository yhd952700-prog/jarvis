# CODE-CHECK 20261228 验证码核查

范围：验证码残留新形状。invite a–e（一次性码影子折叠）、
totp（时刻/标签/备用码张数与 canonical）、pairing a–d
（存活/尝试上限）已判定面不重做，探针只临时目录先实证。
判定归唯一权威 `src/common/totp_value.py`
（`digit_code_or_none` 呈现码判定），pairing 委托
`pairing_value.presented_pairing_code_or_none`，影子折叠
委托 principal 权威，不另立副本。24 家嘲讽按 Hughes 令
常开到变态真狠，本批还账点：影子数字验证码永不匹配、
死重复行遮蔽活配对码、备用码重复行花两次。

真缺陷与修复：
1. **影子数字/分组呈现码永不匹配**：全角/阿拉伯-印度/
   天城文数字 TOTP 与配对码被拒，`123-456`/`123\t456`/
   NBSP 分组被拒，备用码全角字母/tab/NBSP 分组被拒。
   现呈现码判定折叠影子数字与字母、容忍复制分组符；
   字母/下划线/双向控制符/首尾或连排分隔符/ß 扩张
   （ß→SS 铸未发拼写）仍拒绝。TOTP 双引擎 TS 门仍判
   canonical facts，原文不过 IPC 不变。
2. **死重复哈希行遮蔽活配对码**：claim 取首个哈希匹配
   行，过期/已烧的重复行在前时活码照样被拒。现取首个
   存活且主体可判定的匹配行；全死仍 invalid 且不烧
   其他活码尝试数（既有口径）。成功时同哈希行全烧，
   一码领一次。
3. **备用码重复行花两次**：网关与 MfaManager 只消费
   首个匹配行，存量重复哈希/明文行让同一张备用码
   用两次；余量把重复行计两张。现消费全烧、余量去重。
4. **未来 `last_used_step` 读重放**：存量未来/负步让
   正确码永远读 replay 锁死且理由误导。现读畸形记录
   TotpStoreError（登录面 503），垃圾 `now` 的备用码
   路径不变。

验证：守卫 `tests/test_code_check_20261228.py` 先红后绿
7 passed；窄回归 code+totp guards+pairing-d+invite-e
26 passed（`--noconftest` 高载标注，终态以 CI 为准）；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单
+CI 绿轮，本线未删数据）。部署注意：影子数字/分组
呈现码今后匹配已发码；未来 last_used_step 记录今后
503 须管理员重置双重验证。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真验证器 App
（本机缺 pyotp，TOTP 活体计算未跑，判定面守卫覆盖）。
