# avatar-check-h 2026-12-28

范围：头像残留新形状；avatar 首批/b/c/d/e/f/g、mascot、profile-d/e/f/g 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/mascot_value.py`（变体委托 catalog、覆盖线委托 principal、敏感键委托 privacy、PII 委托 redaction、影子词委托 retention，不另立副本）。24 家嘲讽按 Hughes 令常开到变态真狠。

真缺陷与修复：
1. 变体/覆盖线/包裹身份第二账本：alice•bob/alice⁄bob/alice⧵bob/alice⦂bob 等变体标点、alice•/alice。尾变体、«alice» 包裹、组合覆盖线照作 id/事件类型/协作者/seen/persist 段与裸名并存。现拒绝；alice.bob/mary-ann/café/llama3:8b/AT&T/session.open/my avatar.db 保留。
2. 裸邮箱身份被拒：alice@example.com 被 secret 形状读空，与 principal 定版矛盾。现裸邮箱保留，标注邮箱仍拒绝，detail 文本面 PII 单独判定。
3. 标注 PII 与变体同义词 secret 照骑：voter id:/取件码：标注值、magic•link/invite⁄code <value> 照骑 detail/payload。现委托 redaction PII 权威拒绝；password manager/token count 散文保留。
4. 同义词/leet 敏感键照骑 payload：magic_link/invite_code/reset_code/p@ssword/passw0rd/s3cret/api-k3y/t0ken 照进 journal。现委托 privacy 明文字段丢弃；author/token_count/country_code 保留。leet 影子重复键 4uthor 旁 author 整份拒绝，丢弃的 secret 键不碰撞。
5. 影子已知键读空：[prompt]/prompt。/pr0mpt/«prompt»/prompt• 在 detail 面读空/未知。现影子词委托 retention 读真字段，exact 胜，大小写变体仍 first-wins。
6. 垃圾前缀藏真行：10001 条变体行藏协作者、200001 条藏 seen id。现廉价行不吃判定预算。全角 meta seq 读真值。

验证：守卫 tests/test_avatar_check_h_20261228.py 先红 5 后绿 5；窄回归 avatar/mascot 全批 96 passed/2 红（配套修正后复绿）/13 errors（mascot-b fixture 基线，g 批同）--noconftest 高载标注，终态以 CI 为准；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：上述拼写今后拒绝/丢弃，裸邮箱身份保留，影子已知键读真字段。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
