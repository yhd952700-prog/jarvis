# STARTUP-CHECK 20261227 — 启动残留面核查

已覆盖面不重做：桌面启动门 / 网关 startup_profile / /v1/startup
（20261226）、boot autostart、plugin auto-start。
本线探针实证 LifecycleManager.startup/ready + 启动临时清扫
（temp_sweep）残留，判定扩唯一权威 `src/common/startup_value.py`。

## 真缺陷与修复
1. **生命周期假 started/崩/泄密**：垃圾 application 崩
   AttributeError；health 含 token 原样出；ready="false" 照报
   started；health 异常原文骑行。现垃圾/非 callable/异常/非 dict
   读 unknown/error（只留类型名），载荷清洗剔敏感键，只有
   health ok + ready ready 才 started。
2. **清扫垃圾保留期/时钟误删新目录**：age_limit=NaN/负数、
   now=inf 让 cutoff 读 NaN/未来，新产物被当过期删。现判定
   有限非负保留期（显式 0 保留、垃圾回落默认）、epoch
   [0,2100]，垃圾回落默认时钟。
3. **取证沙箱同类误删**：age_limit=NaN 删掉含 master.key 的
   新取证沙箱。现同判定，垃圾回落 30 天保留期。
4. **垃圾目录/上限崩**：directory 容器、max_candidates 容器
   裸崩；巨大上限无界。现目录只认真文本/PathLike，垃圾零扫描；
   上限真 int 钳 [1,64]。
5. **缓存/旗标篡改**：stamp swept_at=NaN 读未过期永久跳过扫描；
   _swept="false" 真值串永久跳过启动清扫。现 epoch 判定、
   旗标只认真 True。

登记残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机启动、
真 sidecar pid 探测（sparse 树缺 sidecar，回归红既有环境）。
