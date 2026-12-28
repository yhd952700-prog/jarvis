# SCHEDULE-CHECK-I 20261228

排程残留新形状；schedule a-g、scheduler a-e、cron a-h、calendar/reminder
已判定面未重做。探针只临时目录先实证。24 家嘲讽按 Hughes 令常开到变态真狠。
判定仍归唯一权威 `src/common/scheduler_value.py`（secret 形委托 distill
`secret_shaped`、身份形状/边缘委托 principal、影子键委托 catalog
`squashed_key`，本地弱 split-secret 副本与 `_text_or_none` 删除；
`JOB_STATUSES` 移入唯一权威，local_scheduler 本地副本删除）。

## 真缺陷与修复
1. 编码/标点拆分 secret 照骑展示面：实体/百分/逗号拼写照进
   presentation/event title/cron description/last_error，filter 照匹配。
   现委托 distill 权威；`100% coverage`/`fish & chips` 保留。
2. payload secret 照骑：编码/拆分 secret 值、影子 secret 键
   （全角 TOKEN）照进 payload/result 落盘与网关。现递归清洗，
   secret 值读 None、secret 键丢弃。
3. payload 影子重复键第二载荷：a 旁全角 a、user_name 旁 userName
   双份。现 squashed 一键首个胜。
4. 垃圾前缀藏真行：secret/空前缀吃光 stats/name/expired/trigger/
   claimed/filter 扫描帽。现有界扫描 100000 收集判定行至原帽。
5. job 身份边缘/注入第二拼写：包裹/边缘/分号/竖线/尖括号/问号/
   井号照作 name/key/group。现委托 principal 形状/边缘 + 注入字符
   拒绝；点式/冒号槽/空格名/café/中文/邮箱保留。
6. 系统 job 名被拒：catalog label 拒绝保留 jarvis.* 主体命名空间，
   jarvis.backup.daily 等系统 job 注册/入队/列表全被拒。现只放行
   exact dotted system job 形。
7. job 行 status/身份不一致：影子 RUNNING 读幻影状态、垃圾状态照骑、
   包裹 key/group/space 照骑。现 status 委托 JOB_STATUSES 判定，
   key/name/group/space 走同一身份判定。

## 验证
守卫 tests/test_schedule_check_i_20261228.py 先红 6 后绿 6；
窄回归 schedule b-g+i + scheduler a-e 69 passed、cron-h+routine-c
12 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：边缘/注入 job 身份今后拒绝，
影子重复 payload 键首个胜，secret 形 payload 值读 None。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
