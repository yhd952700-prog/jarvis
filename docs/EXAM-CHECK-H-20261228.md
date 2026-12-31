# EXAM-CHECK-H 20261228

考试残留新形状（exam a–g、distill/training 已判定面未重做，探针只临时目录先实证全中）。
判定仍归唯一权威 `src/common/distill_value.py`（exam_fold 换拼折叠、exam_text
标注判定、类别/等级包裹词表），评测面消费，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：中文括号包裹来源第二身份、分隔 pin-is 标注照骑、分隔换拼灌题数。

真缺陷与修复：
1. 中文括号包裹与全角分隔来源照骑：【ex-1】/《ex-1》/「ex-1」/『ex-1』/〈ex-1〉/
   〔ex-1〕/【account:alice】、alice－bob/alice＿bob/alice．bob/alice：bob/
   alice／bob/alice＼bob 照作来源身份与裸名并存，secret/org 面早已拒绝。
   现拒绝；alice.bob/alice/bob/mary-ann/café/read:docs/llama3:8b/AT&T 保留。
2. 分隔 pin-is 标注照骑：my.pin.is.<数字>/my/pin/is/<数字>/my-pin-is-<数字>
   照进题面与要点，空格拼写早已拒绝。现 labelled_bad_text 统一判定拒绝
   （exam_text 改走同一权威）；pin count/password manager 散文保留。
3. 冒号/逗号/分号/竖线/CJK 标点分隔与中文括号包裹换拼灌题：alpha:beta/
   alpha;beta/alpha,beta/alpha|beta/alpha，beta/alpha、beta/alpha：beta、
   【alpha?】/《alpha?》/「alpha?」各算一题，要点永不命中规范答案。
   现 exam_fold 折字母侧分隔与中文括号包裹；a+b/a=20b/12:30/1,000/C++ 保留。
4. 中文括号包裹类别/中文标签读未知：《summary》/〈summary〉/summary，/
   summary、/《资料摘要》/「资料摘要」/【资料摘要】/资料摘要。/资料摘要：
   读未知，与【summary】已剥离拼写并存；等级《sensitive》/《敏感》同类。
   现统一 _WRAP_STRIP 剥离读真值；nonsense/non-sensitive 仍未知。

验证：守卫 tests/test_exam_check_h_20261228.py 先红 4 后绿 4；窄回归
exam b–h + distill-f + training-f 44 passed（--noconftest 高载标注，
终态以 CI 为准）；ruff F,E9 本批文件净；premerge 见 journal；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
单题考试满分仍可过门——达标线无最少题数成文口径，未自创门槛，登记待 Hughes 定。
部署注意：中文括号包裹/全角分隔来源与分隔 pin-is 题面今后不计，
分隔/中文括号换拼同题只算一题，包裹类别/标签今后读真值。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真付费通道/真账号。
