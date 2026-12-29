# LOG-CHECK-C 2026-12-28 日志核查续批 c

范围：日志残留新形状；log 首批/b 已判定面（formatter 记录字段、
轮转/scrub/路径穿越/bootstrap）未重做，探针只临时目录先实证全中。
判定仍归唯一权威 `src/common/log_value.py`。24 家嘲讽按 Hughes 令
常开到变态真狠，本批还账点：secret 同义词照骑、垃圾前缀藏真键、
总量无帽 400MB、evil 子类钩子、非文本 encoding 崩 emit。

## 真缺陷与修复

1. **secret 同义词/编号键照骑**：jwt/signature/csrf/dsn/
   database_url/connection_string/backup_code/access_key/
   master_key/recovery_key/auth_code/verification_code/
   one_time_code/cookie/authorization 与 apikey2/password2/
   token2/secret2 此前照进 log extras 与 IPC params（memory/
   context 早已同判）。现丢弃；token_count/country_code/author/
   session_id 与 bool 型 jwt_present 保留。
2. **垃圾/secret 前缀藏真键**：judged_jsonable 只扫前 1000 原始
   行，1000 垃圾键或 api_key_* 藏掉 real。现扫至收集满 max_items
   有效键（扫描帽 max(10000, max_items*10)）。
3. **总量无帽 + -0.0**：只有单容器帽，20×1000×20k 字符串判出
   400MB JSON；-0.0 照骑。现总量预算 20 万节点/800 万文本字符
   （显式宽界按比例放大，技能文档仍判全），超限截断停遍历；
   -0.0 归一唯一零。
4. **evil 子类钩子 + 影子等级**：evil str upper/len 钩子在
   level/message/space 判定中跑，全角 ERROR 读 INFO 丢错误级，
   evil int 比较钩子放行 999，message ESC 终端注入照骑，
   space 边缘空白/bidi 照骑。现 plain base 读取、NFKC 折叠
   等级、message 拒控制/bidi（换行/tab 保留）、space 拒边缘/bidi。
5. **ts/encoding/lines 崩面**：judged_ts 巨整数 OverflowError
   崩、bidi 字符串照骑；base64/hex/rot13 非文本 encoding 照收
   emit 才崩丢记录；日志行生成器抛 RuntimeError 崩分析面。
   现 ts 有界 plain、字符串只认 ASCII 可打印，encoding 须
   text codec，lines 迭代异常读 None。
6. **Windows 别名路径**：ADS `x.log:evil`、设备名 CON/con.log、
   尾点/尾空格、bidi、编码穿越 `logs/%2e%2e/evil.log` 照过
   judged_log_path，tail 同病（含全角 ．．）。现组件级拒绝，
   真盘符 `C:/logs/x.log` 保留。

## 验证

守卫 tests/test_log_check_c_20261228.py 先红 6 后绿 6；
窄回归 log 首批/b/c + failure-d 23 passed（--noconftest 高载
标注，稀疏树补 sidecar 后 log_analysis 绿，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。部署注意：上述 secret 键今后丢弃，超总量
extras 截断，非文本 encoding/Windows 别名日志路径拒绝，
全角等级读真等级。如实未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号。
