# OFFICE-CHECK 20261227

范围：办公室残留面——esign/doc-comment 两台账 + office
require_space/require_text + 两双引擎信封 space 判定；
company-check 办公室行/布局、space/member、scheduler
office 排期已判定面未重做。探针只临时目录先实证全中
（真判定 + 假判定篡改变体）。判定唯一权威
`src/common/office_value.py`，TS 核心仍是转移表/文本
上限权威，Python 转移镜像只作 verdict 对账、守卫与
TS 文件 parity 断言。

## 真缺陷与修复
1. **容器/evil stringify 落库**：容器 title/author/space
   repr（含 secret）照存，evil str 子类钩子崩且 secret
   外抛，信封 space 容器 repr 进 IPC。现 exact 形状
   判定，垃圾中性拒绝零回吐。
2. **int document_bytes 哈希零字节**：`document_bytes=5`
   照算 digest 建单。现只认 exact bytes/bytearray，
   sha 只认 exact 文本形状。
3. **verdict 回填未判定**：篡改 transition target 照写
   任意状态、垃圾 approve action 落穿自批成功、篡改
   rowcount changed 对不存在行报成功。现 exact verdict
   形状（额外 secret 键拒绝）+ staged facts 对账，
   垃圾零写入，doc 写事务内对账失败回滚。
4. **假值串 include_resolved**：`"false"` 照含已解决
   批注。现只认真 True。
5. anchor 页/偏移无界（1e9/1e12 照存）、quote 容器
   repr 落库、parent/row id 容器绑参崩。现 exact
   有界判定，中性拒绝/空。
6. **篡改存量行**：approved 无审批人/引用照推进发送、
   坏 sha 照回、anchor secret 键/resolved="false" 文本
   读真、坏 JSON 一行拖垮整表。现行判定清洗，垃圾行
   读面不可见（不回写不删），列表封顶 10000。

## 验证
守卫先红 6 后绿 7 passed（含 TS parity）；窄回归守卫+
dual office esign/doc-comments+office candidates
**30 passed**（`--noconftest` 高载标注，终态以 CI 为准，
真 TS 通路在内）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；meeting/invoice/business-card/
scheduling 调用方形状另面未重做。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真签署。
