# AUDIO-CHECK-C 2026-12-28

范围：音频残留影子/保留身份、-0.0、duration_text 影子拼写；
audio 首批/b、voice/speech 已判定面未重做，探针只临时目录先实证。
判定仍归唯一权威 `src/common/audio_value.py`，身份委托
`session_value.session_id_or_none`、数值串委托
`timestamp_value._numeric_text`，不另立副本。

真缺陷与修复：
1. 全角 playlist/track/space id 是第二身份，西里尔同形、
   保留占位（null/none/undefined/n/a/global_legacy/role:admin）、
   纯标点 id 照骑。现规范一身份，上述拒绝，café/中文保留；
   playlist_space 保留占位读 None。
2. 时长与 wav 样本 -0.0 第二零，归一 +0.0。
3. duration_text 下划线影子拼写照收、全角数字读垃圾；
   现委托数值串唯一拼写，下划线拒绝、全角读真值。

验证：守卫 `tests/test_audio_check_c_20261228.py` 先红 4 后绿 4；
窄回归见 journal（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：全角身份今后规范为一身份，同形/保留身份拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号音频。
