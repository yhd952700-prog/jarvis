# SKILLS-GUARD-CHECK 2026-12-27 技能守卫核查

范围：技能守卫残留面——扫描缓存信任形状、缓存扫描缺失路径、
evil 子类冒充信任/来源、垃圾 findings 的安装决策/报告/载荷、
超大可扫文件、特殊文件、界外符号链接内容、网关确认旗标。
threat-check（fail-open/安装决策/缓存形状首批）、
credential-check-c（provider-key 提升）、skillspector-gate
已判定面未重做，探针只临时目录先实证全中。判定扩唯一权威
`src/common/threat_value.py`（exact 类型、severity 白名单、
findings 呈现判定），严格 JSON 委托 atomic_value、缓存落盘
委托 atomic_write 唯一权威。

## 真缺陷与修复
1. **植入缓存放行**：默认包旁 `.scan-cache` 可由被扫包作者
   预置（digest 与 source identity 均可算），dangerous 技能
   以 safe verdict + 空 findings 从缓存放行。现只有显式
   cache_dir 才信任缓存，无 cache_dir 一律 fresh 扫描。
2. **缓存符号链接覆盖**：cache_file 为预置 symlink 时
   write_text 跟随覆盖目标文件。现 symlink 的 cache_root/
   cache_file 一律不用，落盘走 atomic_write 原子替换。
3. **缓存垃圾行照信**：severity=`banana` + safe verdict
   照装、额外 `api_key` 键骑行 provenance、重复键翻
   verdict、rules 不对账、无界读。现 exact 键集、severity
   白名单、rules 对账、严格 JSON（重复键作废）、8MB 有界
   读、provenance 只由判定字段重建。
4. **缓存扫描缺失路径崩**：scan_skill_cached(不存在) 在
   digest 处 FileNotFound 裸崩。现读 dangerous fresh 结果。
   digest 改分块读，符号链接只哈希目标文本不读界外字节。
5. **evil 子类冒充**：str 子类 strip() 返回 `builtin` 读
   builtin 信任、split() 返回 `openai/skills` 读 trusted
   来源；垃圾 trust_level=0/"" 回落 trusted 来源。现判定
   全 exact 类型，trust_level 在场即判定不回落，代理字符
   标签读默认。
6. **垃圾 findings 放行/崩/骑行**：dict 行 critical、
   裸串 findings、None severity 在 should_allow_install
   被跳过读 allow，format/payload 裸崩或容器 secret repr
   骑行。现垃圾 findings 读 critical，报告/载荷逐字段
   判定呈现。
7. **超大文件无界扫描挂死**：可扫文件整读入内存全量正则，
   3MB 文件挂住安装门。现有界读 2MB，超限 critical
   `oversized_unscanned` 绝不读干净；`skill="false"` 不再
   启用技能专属规则（只认真 True）。
8. **特殊文件隐形 + 界外内容泄漏**：FIFO 在技能内 verdict
   safe；界外符号链接目标内容被扫描、匹配行（含 secret）
   与界外绝对路径进 findings。现 special_file critical，
   界外链接不扫内容、match 不带目标路径。
9. **网关确认旗标强转**：enforce_skill_guard
   `bool(confirm_permissions)` 使 `"false"`/1 强装 caution。
   现只认真 True，与 manifest 装前门同口径。

## 验证
守卫 `tests/test_skills_guard_check_20261227.py` 先红 8 后绿
8 passed；窄回归守卫+threat+skill-scan-gate+tier1-e
skillguard+credential-check-c 40 passed / 4 红为稀疏树缺
sidecar 既有环境（stash 基线同 4 红，`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）；显式 cache_dir 内的 exact 形状
植入缓存仍按缓存信任模型服务（调用方须给可信目录）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真技能包。
