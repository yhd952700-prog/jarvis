# UPLOAD-CHECK 2026-12-27

范围：tus 会话残留面（记录形状 / Upload-Metadata / upload id）。
封顶读取（upload-capped-sweep）、tus PATCH 流式（upload-sweep2）、
per-upload 锁上限、安全文件名未重做。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮）。

## 真缺陷与修复（判定唯一权威 `src/common/upload_value.py`）

1. **内层 id 穿越**：磁盘记录 `id` 写成 `../../victim` 照样载入，
   `_discard`/`_finalize` 拿它拼路径删/搬 tus 目录外文件（探针
   实证 victim 被删）。现内层 id 必须与文件名 id 逐字一致，
   `_discard` 未判定 id 直接 no-op。
2. **length 篡改绕上限**：容器崩 `int()`，字符串/bool/负数/
   天文数照收，篡改 length 可绕 10MB 上限续传灌盘。现只认
   上限内真整数。
3. **文本/时刻容器崩或骑行**：`expires_at` 容器/inf 崩过期头，
   filename/path/account/principal 容器直达路由。现全判定
   有界真类型、有限时刻，未知键丢弃，垃圾记录读不存在。
4. **垃圾 id 500**：HEAD/PATCH/DELETE 垃圾 id 抛 ValueError
   变 500。现中性 404，与不存在同口径不可枚举。
5. **metadata 无界**：对数/键/值无上限（探针 5000 对、30 万字
   值），重复键后者静默覆盖。现 32 对/键 64/值 4096，重复拒。

## 验证

守卫 `tests/test_upload_check_guards.py` 先红（模块缺失+探针
实证）后绿 10 passed；回归守卫+upload-sweep2+capped 19 passed
（`--noconftest` 高载标注，终态以 CI 为准）；tus resumable
10 红为稀疏树缺 sidecar 既有环境（stash 对照同红，
epoch_expired fail-closed 410）。

未验：CI 终态、全量 conftest、常驻旧树、真 tus 客户端、
Windows 真机。
