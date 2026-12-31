# CHAT-CHECK-F 2026-12-28

聊天残留续批 f；chat a/b/c/d/e、participant-c 已判定面不重做。
判定仍归唯一权威 `src/common/chat_value.py`（附件段归
`attachment_value.py`），拆分 secret 委托 grant、命名空间委托
principal_names、Windows 茎委托 path_value，不另立副本。
24 家嘲讽常开到他们嘲我们变态真狠；本批还账点：secret 换分隔符
进标题/幂等键、篡改 error 状态读 completed、编码穿越附件、
命名空间身份第二份。

## 真缺陷与修复
1. 分隔拆分 secret（`s.k-`/`s@k-`/`sk_-`/`ghp/.`+token）照骑
   标题/标签/幂等键。现 grant 权威同判；`docs/guide: intro`、
   `100% coverage`、café/中文保留。
2. 影子 role/status：全角 `ｅｒｒｏｒ` 存量读 `completed`
   （伪造成功）、全角 role 被拒而共享面已折叠。现统一
   `_shadow_token` 折叠读真值，未知仍拒（`ｓｙｓｔｅｍ` 拒）。
3. 附件编码穿越 `%2e%2e/`、`a%2fb`、尾点段 `dir./`/`a.txt.`、
   PUA 路径、大小写影子重复 `a.txt`/`A.TXT` 照骑。现拒绝/
   存量读面丢弃；café/中文路径保留。
4. 命名空间/ADS 身份：`agent:alice`/`agent.alice`/`bot:alice`/
   `alice:ads` 照作 principal/参与者/属主/thread id 第二份，
   `human:alice` 与 `alice` 双历史。现 human: 折叠、其余拒绝；
   `llama3:8b`/café/中文/生成 thread id 保留。共享面另拒
   编码/穿越/Windows 设备/PUA 拼写。
5. 正文 PUA/行分隔/CGJ 照骑模型上下文，标签 PUA 照骑。现写面
   拒绝、存量读面丢弃；emoji VS/café/中文保留。

## 验证
守卫 `tests/test_chat_check_f_20261228.py` 先红 5 后绿 5。
窄回归与 ruff 见 journal（`--noconftest` 高载标注，终态以 CI 为准）。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
部署注意：命名空间/ADS principal 与参与者、编码/尾点附件、
PUA 正文今后拒绝，存量此类行读面清洗/丢弃；`human:` principal
今后折叠到裸名同一历史。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
