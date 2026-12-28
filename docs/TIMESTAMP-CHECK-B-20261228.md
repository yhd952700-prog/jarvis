# TIMESTAMP-CHECK-B 2026-12-28
残留影子/evil/巨值：clock_jump_threshold evil str strip 钩子崩导入面、下划线影子拼写照收；judged_epoch 数值串下划线照收；portable judged_epoch_iso evil str/float 钩子崩、巨 int float() Overflow 崩；avatar Snapshot.updated_at_iso inf/巨值崩 to_dict、bool 读 1970。
修复：timestamp_value._numeric_text 唯一数值串拼写（exact str、NFKC 全角读真值、下划线/隐形控制符拒绝）；clock 委托之；portable 委托 judged_epoch（零/负读空旧口径、naive UTC 渲染不变）；Snapshot 委托 epoch_utc_iso_or_none。
守卫 tests/test_timestamp_check_b_20261228.py 先红4后绿4；窄回归 timestamp首批+portable+本批 19 passed（--noconftest 高载标注，终态 CI）；ruff F,E9 净。存量坏行不回写不删。未验 CI/全量/常驻/真机。
