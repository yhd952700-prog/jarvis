# sensitivity-check-b 20261228
敏感判定残留 fail-open 修复，唯一权威 `src/common/router_value.py`。
- 词表补 critical/top_secret/classified/pii/personal_data/restricted_data/confidential_data/internal_only/敏感/机密/绝密/秘密/隐私；连字符/空格折叠。
- 数值 >=1（int/float 有限）算敏感；list/tuple/{level|value} 容器任一敏感即敏感。
- 影子重复键任一敏感即敏感（旧 first-wins low 盖 high fail-open）。
- classification/data_classification/privacy/confidentiality/sensitivity_level/data_class 键认读；嵌套 list 下钻；dict 子类 unbound 读取不 fail-open 不跑钩子。
守卫 tests/test_sensitivity_check_b_20261228.py 红5→绿5；router 回归 33 passed（--noconftest 标注）；ruff F,E9 净。存量坏行不删。未验 CI/全量/真机/真模型。
