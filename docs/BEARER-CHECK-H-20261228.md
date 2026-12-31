# BEARER-CHECK-H 20261228
持有者核查续批 h：判定仍归唯一权威 src/common/token_value.py
shared_secret_or_none/_placeholder_secret，不另立副本。
探针实证（临时目录假值）：常见弱词垫数字（baseball/soccer/charlie/
jessica/pepper/pokemon/diamond/ginger）、季节+年份垫尾
（summer2024abcdxx）、小键盘走位（741852963/147258369/789456123）、
斜行键盘走位（1qazxsw23edcvfr4/zaq1xsw2cde34vfr）、隔字母序列
（acegikmoqsuwy/bdfhjlnprtvxz）此前过 16 地板照授权。
修复：弱词表补常见词与季节；弱词+年份（1970-2039，短值）同判；
走位序列补小键盘/斜行/隔字母。随机 secret 与长 passphrase 保留。
守卫 tests/test_bearer_check_h_20261228.py 红5绿6；窄回归
h+g+e 17 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；tests 零删除。
部署：上述弱 secret 今后拒绝，须轮换。存量坏行不删。
未验：CI 终态/全量 conftest/常驻旧树/Windows/真账号。
