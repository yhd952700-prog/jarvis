# STARTUP-CHECK 20261226 — 启动面核查

manifest-check 已覆盖 startup_manifest 线程字段，未重做。
本线探针实证桌面启动门 / 网关 startup_profile / /v1/startup
残留，新唯一权威 `src/common/startup_value.py`。

## 真缺陷与修复
1. **桌面门形状垃圾崩/repr**：base_url/reason 容器崩，
   errors 非 dict 行崩、step/error 容器 repr（token 骑行），
   plugins total="x"/NaN 崩，elapsed 容器 repr，timeout="x" 崩。
   现全判定清洗，坏行跳过、计数只认真数。
2. **假 reachable/legacy/活着**：reachable="false"、
   legacy="false"、is_alive 回 "false" 全读真，可把用户
   放进死页面。现只有真 True。
3. **wait 参数垃圾崩**：timeout/min/max interval 垃圾
   比较崩。现判定回默认，snapshot 形状垃圾读 starting。
4. **profile 阶段 extra 覆盖/泄密**：mark extra 可覆盖
   elapsed_ms/delta_ms 编造阶段耗时，approval_id/nested
   token 进 /v1/startup stages 且活别名可外改。现保留键
   不可覆盖、只留标量非敏感键、基线/读面拷贝。
5. **后台步骤假成功**：ok="false" 真值不记错误、状态
   不 failed；elapsed NaN 照存；name/error 容器骑行。
   现只有真 True 成功，垃圾读失败+0ms+未知步骤。
6. **run_id bool 冒充代际**：run_id=True 等于第 1 代，
   旧线程可写新一轮状态。现只认真 int；argv 裸串
   "--profile-startup" 此前逐字拆读不到，现认单串。
7. **/v1/startup 清洗崩/泄密**：_sanitize 循环结构
   RecursionError，approval_id/token/password 原样出，
   plugins failed="false" 比较崩 500。现唯一权威清洗
   （敏感键剔除、循环截断、host 遮蔽保留），插件计数判定。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest（高载 OOM，如实标注）、
常驻旧树、Windows 真机启动。
