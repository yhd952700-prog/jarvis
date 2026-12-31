# STORE-CHECK 20261227

范围：IntelStore（src/intel/store.py）osi_* 写/读面 + 许可证/建议
verdict 回填（licenses.py/proposals.py）；sqlite_store/database
已判定面未重做。探针只临时目录先实证全中。判定唯一权威
`src/common/store_value.py`，secret 键名委托 redaction。

## 真缺陷与修复
1. **假值串旗标读真**：`allowed="false"`/`requires_note="false"`/
   `adoptable="false"` 落库为 1（copyleft 读可采用）。现 flag_int
   只认真 bool，垃圾 ValueError 零写入；存量 'false' 文本行读面
   清洗为 0，不回写不删。
2. 容器/evil/十万字字段裸崩 ProgrammingError 或照存。现 exact
   有界判定，中性拒绝零回吐；读面 repo_url 同判。
3. limit 垃圾崩、负数回绕、True 读 1、0 读全表。现 exact int
   1–10000，None 全表。
4. stars 负数照存、topics 裸串照存、details secret 键明文落库。
   现 stars exact 非负、topics/file_paths exact 文本表、details/
   change_history 清洗 secret 键+有界有限形状。
5. db_path 空串静默临时库、容器/数字裸崩。现 exact 有界判定，
   `:memory:` 保留。
6. **verdict 回填未判定**：`bool(payload["allowed"])` 假值串读真、
   容器 str() repr 骑行、adoptable indices -1 回绕/越界/重复。
   现 judged_bool/exact_text/judged_indices 判定，垃圾中性拒绝；
   raw_sha256 空串（unknown 旧口径）保留。

## 验证
守卫先红 8 后绿 8 passed；窄回归守卫+intel store/licenses/
changes/gap **42 passed**（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 见 journal。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、Windows 真机、真账号/真抓取。
