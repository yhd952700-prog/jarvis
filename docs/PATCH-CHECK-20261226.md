# PATCH-CHECK 20261226
范围: src/selfmod/patcher.py 补丁面残留 (selfmod-check/overlap-check 已覆盖面未重做), 探针先实证。
新唯一权威 src/common/patch_value.py, 委托 selfmod_value/capability_value/ledger_value。
真缺陷与修复:
1. diff 保真: 仅换行/CRLF 变更、空文件创建原 diff 为空, 人审看不见变更。现 keepends diff, 空文件变更显式文件头。
2. 形状崩面: edits=None/裸串、caps 字符串/bool 原 TypeError 或强转。现判定拒绝 InvalidEdit, diff 总量按字节计。
3. render/hash: 容器 id/status/title/diff 原 repr 骑行或崩, 裸串 test_command 冒充命令。现单行/命令/文本判定, 垃圾读未知/未配置。
4. apply 批原子性: 重复路径照过、非法编辑在后时前件已落盘半批、目录目标崩。现整批预校验(形状/路径/重复/目录/UTF-8)后才落盘。
5. read_text: FIFO 原挂死, 大小竞态可超 cap 读入。现只认普通文件, 有界读 cap+1, 垃圾 cap 拒绝。
验证: 守卫先红 3F+FIFO 挂死(timeout) 后绿 4 passed; 回归 patch+selfmod-check+diff-confirm+path-policy+patch-generator 98 passed (--noconftest 高载标注, CI 终态为准); ruff F,E9 净。
未验: CI 终态、全量 conftest、常驻旧树、真账号自改全流程。存量坏行不回写。

## 续批 b (patch-check-b)
范围: src/selfmod/generator.py generate/generate_all/_load_findings + patcher apply 中途失败 (patch-check/selfmod-check-b 已覆盖面未重做), 探针先实证。判定扩 src/common/patch_value.py 唯一权威。
真缺陷与修复:
1. 输出根逃逸: finding id ".."/"." 过旧 safe-id 正则, 记录写到输出根外; 预置符号链接目录同样逃逸。现 id 只认单层普通名 (点开头/结尾拒), 符号链接目录拒, 落盘后复核父目录。
2. 垃圾形状崩: finding/workspace/out_dir 容器原 Attribute/TypeError; raw 非 JSON/代理字符在建目录后崩留半记录。现入口判定拒绝, raw 有界 JSON 清洗, 先序列化后建目录。
3. generate_all: 裸串/None/垃圾条目中途崩留半批无 _run.json; 重复 id 静默覆盖且汇总双计。现整批预校验 (形状/id 安全/唯一) 后才写。
4. _load_findings: 非 dict gaps 静默丢弃 (违不静默丢), 坏 JSON 原始异常, 垃圾路径崩, 无大小上限。现判定拒绝 SelfModError, 有界读 16MiB。
5. apply_edits: 写失败中途半落盘 (父路径是文件时前件已改), 符号链接/FIFO 目标静默替换, 垃圾 tree/policy 崩。现整批预校验 (符号链接/非普通/父路径/快照) + 中途失败回滚已应用前缀。
验证: 守卫先红 7 后绿 7 passed; 回归 patch+generator+selfmod-check-b 25 passed, selfmod guard/copy/diff/path/gates 119 passed (--noconftest 高载标注, CI 终态为准); ruff F,E9 净。
未验: CI 终态、全量 conftest、常驻旧树、真账号自改全流程。存量坏行不回写。
