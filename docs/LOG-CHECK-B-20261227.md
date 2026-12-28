# LOG-CHECK-B 2026-12-27 日志核查续批 b

范围：日志残留面——轮转 handler/writer 构造与篡改属性、
`rotate_backups`、日志路径穿越、legacy scrub 符号链接、
formatter 垃圾/巨消息、bootstrap 尾读。log-check 已判定面
（formatter 记录字段/filter/log_event/结构化嵌套/分析）与
journal/retention/settings 既有权威不重做。探针只临时目录先实证。

## 真缺陷与修复（判定扩唯一权威 src/common/log_value.py）

1. **轮转构造垃圾崩/假值**：`maxBytes="false"`/容器/inf 裸崩、
   bool 读 1、backupCount 十亿（轮转 range 挂死）/负数、空文件名
   解析成家目录、垃圾 encoding 照收 emit 才丢。现构造全判定中性
   ValueError（maxBytes exact 0..1GiB、backupCount 0..100、
   encoding 须已知 codec、delay/redact exact bool、路径 judged）。
   篡改公共属性后 emit/write 以构造判定值为准，合法改动仍生效，
   记录不丢、redact 不被 `"false"` 串翻转；writer 容器/bytes
   数据中性拒绝，不再假成功写空。
2. **日志路径穿越**：相对 `../evil.log`、`logs/../../evil.log`
   与绝对尾 `.../logs/../../evil.log` 解析出数据目录外，配置
   filename 可把日志写到任意相对位置。现任一 `..`（含反斜杠
   Windows 形态）中性拒绝；`_normalize_runtime_config` 同判
   handler class/filename/maxBytes/backupCount/encoding 与
   formatter format/datefmt/style，垃圾配置可见报错零回吐。
3. **scrub 符号链接**：日志目录里预置 `jarvis.log` 链接指向
   目录外文件，scrub 跟随改写目录外文件；marker 链接冒充
   已清理（或 dangling 时 write-through 建目标）。现链接条目
   一律跳过、marker 链接先删再真清理并原子落 marker；
   scrub 入口容器/max_bytes 垃圾读 False/[] 不崩。
4. **formatter 垃圾/巨消息挂死**：容器 format/style 裸崩；
   记录 vars 非字符串键崩 StructuredJsonFormatter、顶层
   `api_key` 键名骑行；10 万字单 token 消息脱敏正则挂死
   超过一分钟。现 formatter 参数判定、extra 只认字符串键经
   judged_jsonable（secret 键名丢弃、封顶 100 键）、
   message/error/文本通道脱敏前封顶 4000 字加截断标记。
5. **bootstrap 全文件读**：`read_bootstrap_log` 为看最后几行
   整文件读入。现尾部 256KiB 有界读，首行残片丢弃。

## 验证

守卫 tests/test_log_check_b_20261227.py 先红 5 后绿 6；
窄回归 log 两批+journal+rotation+multiprocess+retention+
redaction-leak 共 62 passed（--noconftest 高载标注，终态以
CI 为准；稀疏树补 config 后 rotation/multiprocess/leak 39 全绿）；
ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。脱敏正则长 token 二次方本身归
redaction 权威，本线以日志面封顶兜底。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
