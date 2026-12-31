# PRIVACY-CHECK-E 20261227

范围：隐私残留 exact/secret/无界/一致性形状；privacy 首批/20261227/b/d、gdpr a/b、pii/redaction/leak 已判定面未重做。探针只临时目录假值先实证全中。判定仍归唯一权威 `src/common/privacy_value.py` + `src/common/screen_privacy.py`。

## 真缺陷与修复
1. **预算退款**：存量 spent 坏 space 行静默丢弃、重复归一 space 后行小额覆盖，restore 退回全额预算。现坏行整账 fail-closed（None→耗尽），重复归一取大额。旧守卫部分恢复断言同步新契约（零删除）。
2. **dp 崩溃**：epsilon=1e-320 使 Laplace scale 溢出 inf，round 崩 OverflowError。现 judged_epsilon 下限 1e-6，noise 非有限再拒。
3. **审计记录 unsafe/无界**：bidi（Cf）键/值骑行入链；多条各自合法的近 1M 字符串使 secret 扫描/canonical 无界（20MB 探针挂死）。现 Cc/Cf/Cs/Zl/Zp 拒绝，总字符预算 1M 先于扫描扣减；明文字段判定巨键只查尾部。
4. **链身份不一致**：verify 按原始 entry 哈希，space_id 带空白的伪造条目照过（judged 身份与哈希身份不符）。现按 judged body 哈希。
5. **屏幕 exact 形状**：evil-eq 对象/str 子类使 contains_sensitive 读 False；evil list 迭代器造 OCR 行；evil regions/fill 迭代器造遮蔽区/填充色；PrivacyReport 篡改负计数照进 total/as_dict。现全 exact 类型，报告读面重判定。
6. **逐行遮蔽二次方**：8000 重复行 difflib 对齐约 16s。现 500 行分块联合遮蔽（块内跨行同判），行数封顶 100000、超界读空不回未遮原文；单文本封顶 4M 字符读空。
7. **轮换重复**：同 key 重复元数据行产两条 due。现每 key 一条。

## 验证
守卫 `tests/test_privacy_check_e_20261227.py` 先红 7 后绿 7；窄回归 privacy 五批+screen 27 passed/1 skipped，ocr/screen/iban 17 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗/耗尽不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）；分块边界（每 500 行）跨行敏感串不在同一联合块，块内跨行同判；epsilon<1e-6 部署须改用 >=1e-6。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
