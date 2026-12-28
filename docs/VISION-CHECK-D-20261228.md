# VISION-CHECK-D 2026-12-28
视觉残留影子/隐形/一致性形状；vision a/b、language vision 已判定面未重做，探针只临时目录先实证全中。判定仍归唯一权威 `src/common/vision_value.py`，标签委托 catalog、文件名段委托 path、深拷贝委托 crm（同批修其 exact 残留）。

真缺陷与修复：
1. 全角 modality/label/keyword/space/format 第二身份，homoglyph modality 照收 → 标签权威规范一身份，影子拒绝，café/中文保留；keyword 全角与真词去重，纯标点不命中。
2. evil str/list/dict 子类钩子崩 modality/keywords/relations/dict/allowed/bound → exact 类型，容器扫描有界 1000。
3. text bidi 控制符骑行、evil str 照进 → exact str/bytes，Cc/Cf/Cs/Zl/Zp 剥除（换行/tab/ZWNJ/ZWJ 保留）。
4. filename CON.png/ADS/全角分隔符照收（Windows 读另一文件）→ NFKC+分隔符取裸名后委托 path 段判定，别名读默认，中文名保留。
5. bound 巨数字串崩 int()、evil int space 崩 → 数字串有界 18 位、全角数字规范，exact int。
6. 深拷贝 nested evil 崩、影子重复键双骑、bidi 键、-0.0 → crm 权威 exact 类型、键 NFKC 一身份先到为准、隐形键丢弃、-0.0 归一。

验证：守卫 tests/test_vision_check_d_20261228.py 先红 6 后绿 6；窄回归 vision a/b/d+perception+multimodal+image_batch/format+crm+language 48 passed / 1 红 stash 基线同红（环境缺 ctranslate2，--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。部署注意：全角身份今后规范为一身份，CON/ADS 文件名读默认。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真摄像头/引擎。
