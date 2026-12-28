# DEBUG-CHECK 2026-12-27

范围：调试残留面——gateway/tech_ops_api 请求形状、api_debug
请求体/响应 json、白名单主机形态、日志行物化；api_debug/
log_analysis/db_guard 本体 ops-check 已判定未重做。探针只
临时目录先实证全中。判定唯一权威 `src/common/ops_value.py`
（judged_request_body_or_none、host 形态），日志行上限归
log_value，TS 核心仍是门序判定权威。

## 真缺陷与修复
1. **请求体未判定**：spec json 深 5000/五百万字/NaN、data
   容器/五百万字节、json+data 双给全照送 transport。现 exact
   有界形状判定（深度/节点/字符封顶、有限数、双给拒绝），
   secret 键名合法载荷保留。
2. **响应 json 全量回吐**：body 截断 64KiB 时 json 仍解析
   全量返回，secret 键/百万字 blob 原样进前端。现截断时
   json=None，未截断经 judged_jsonable 清洗封顶。
3. 垃圾 transport 响应（None/无 headers）裸崩 AttributeError。
   现形状判定中性拒绝。
4. **白名单形态永不命中**：env 条目 `https://host`、
   `host:8443`、`*.host`、`user@host` 照收却永不等于解析
   host，操作者以为已放行。现只认裸主机名（尾点/大小写
   归一），垃圾条目丢弃 fail-closed。
5. 网关模型无界：space 十万字、lines 二十万行、url/headers/
   db/sql 无界、max_rows bool 读 1。现 Field 上限 + StrictInt。
6. 日志行无界物化：judged_log_lines 全量 list() 后才轮到
   TS take 封顶。现有界迭代 5001（哨兵保 truncated 判定），
   超长行截 20000。

## 验证
守卫 `tests/test_debug_check_20261227.py` 先红 6 后绿 6；
窄回归守卫+ops+tech_ops+dual tech api **52 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号/真外发。
