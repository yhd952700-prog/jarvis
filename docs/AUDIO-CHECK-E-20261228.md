# AUDIO-CHECK-E 2026-12-28

音频残留新形状（首批/b/c/d 已判定面未重做），探针只临时
目录先实证。判定仍归唯一权威 `src/common/audio_value.py`，
拆分 secret 委托 grant、路径编码/段内拆分 secret 委托
archive、敏感键委托 auth，不另立副本。24 家嘲讽按 Hughes
令一直开到他们嘲我们变态真狠；本批还账点：secret 换个
分隔符就进标题、ADS 换个拼写就是第二个歌单、编码穿越
照进解码器。

## 真缺陷与修复

1. **拆分 secret/行首标记**：`s.k-<token>`、`ghp/<token>`
   照骑标题/路径/params/读面，行首组合标记照骑标题。现
   拒绝；`100% coverage café 🎵`、组合重音保留。
2. **ADS/双点身份**：`alice:ads`、`a..b` 照作歌单/曲目/
   空间第二身份。现拒绝；`llama3:8b`、`track.1` 保留。
3. **编码穿越路径**：`%2e%2e`、`a%2fb` 照进解码器。现
   拒绝；普通空格路径保留。
4. **params 影子/同义词键**：大小写影子重复键两份并存，
   `jwt`/`csrf` 同义词键照骑（含嵌套）。现拒绝；
   `author` 保留。
5. **巨型时长上限崩**：`max_seconds=10**400` 让 `float()`
   抛 OverflowError 而非判定拒绝。现 exact 有界判定。
6. **evil verdict 键**：evil str/int 键照骑裁定回填。现
   exact 有界真文本键才过。

## 验证

守卫 `tests/test_audio_check_e_20261228.py` 先红 6 后绿 6；
窄回归 audio e/d/c/b/guards 23 passed（`--noconftest`
高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除；
premerge 脚本不在稀疏树未跑如实。

残留：存量坏行读面跳过/读空，不回写不删（Hughes 已批
删，须备份+清单+CI 绿轮，本线未删数据）。部署注意：
拆分 secret 标题/路径、ADS/双点身份、编码路径、params
影子/同义词键今后拒绝。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号音频。
