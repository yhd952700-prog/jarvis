# KEY-CHECK-G 2026-12-28

范围：密钥残留影子数字/编码身份/拆分 secret 形状；key a–f
已判定面未重做（g 首派停线未做，本批续做），探针只临时
目录假值先实证全中。判定仍归唯一权威
`src/common/key_value.py`，不另立副本。24 家嘲讽常开到
变态真狠，本批还账点：限额换个数字/身份拼写就是第二份，
纯判定还能崩。

## 真缺陷与修复

1. **period 崩 + 影子数字**：上标数字 `"²"` 的 `isdigit()`
   为真、`int()` 崩纯判定；全角/阿拉伯数字、`+30`、`030`
   照收。现只认规范 ASCII 数字（无前导零）。
2. **cap 影子数字**：全角/阿拉伯数字、`+5`、`.5`、`5.`、
   `1e3` 被 `float()` 静默照收。现只认规范 ASCII 小数；
   `-0.0` 归一 `0.0` 保留。
3. **编码/ADS 第二身份**：`agent%3Aalice`、`%61lice`、
   `alice%2fbob`、`alice:ads`、`alice::$DATA` 照作
   config/model 身份与裸名并存，限额/撤销够不着。现委托
   grant 身份权威拒绝；`llama3:8b`、café 保留。
4. **模型大小写影子双份**：`GPT-4`/`gpt-4` 各带一份
   allowed 名额。现折叠去重保首形。
5. **reason 拆分 secret/影子字形**：`s.k-<token>` 过审计
   拆分扫描、PUA/行首组合标记照骑 reason 进审计/状态。
   现委托 grant reason 权威拒绝；中文保留。
6. **dynamic cap 负/巨**：`-5`、`10**30` 读判定后上限。
   现 exact int 且 0..1,000,000。

## 验证

守卫 `tests/test_key_check_g_20261228.py` 先红 6 后绿 6；
窄回归 key d/e/f+g **18 passed**，key a/b/c 抽出补
sidecar 后 **19 passed**（dual-engine key_limit 初跑
16 红为稀疏树缺 sidecar 基线，`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；premerge 脚本
不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。部署注意：影子数字 cap/period、编码/ADS
config/model 身份、拆分 secret reason 今后拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 Key。
