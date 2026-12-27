# CONFIRM-CHECK 20261227

范围：automation 确认票据 + host_command 确认开关残留面（consent-check-b 网关确认门已判定未重做）。判定唯一权威 `src/common/confirm_value.py`。

真缺陷与修复：
1. 票据 expires_at 篡改文本/远未来照消费（SQLite TEXT>REAL）、inf 消费后崩。现 created/expires 有限数值+窗口判定，篡改读 expired 不消费。
2. 超长 principal 签发崩 ValueError 且已落行。现 identity 判定拒。
3. db_path 空串静默临时库、容器裸 TypeError。现判定中性 AutomationError。
4. 开关存量文件 "false"/0 篡改关确认、超大文件无界读照关。现只有真 bool、64KiB 有界，余默认开。
5. set 保留额外键 secret 骑行、updated_by 无界/控制符落盘、describe 回吐原始 env。现白名单落盘、updated_by 有界单行、env 只回已知拼写。

验证：守卫先红 4 后绿 4；回归 confirm+consent-b+automation-check 54 passed（--noconftest 高载标注）；ruff F,E9 净。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。存量坏行不删。
