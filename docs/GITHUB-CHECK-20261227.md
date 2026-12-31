# GITHUB-CHECK 20261227
范围: github_adapter 残留面 (intel github_client 已判定不重做, digest TS判定不动)
判定唯一权威 src/common/github_value.py
缺陷: http base 明文送token/凭据URL; parse容器崩+private/merged假值串读真+extra secret骑行; 写payload private/draft假值串、labels/assignees裸串、milestone垃圾照发; list/search垃圾崩 total_count垃圾; state串崩; connect垃圾login假连接; 响应无界/rate头int崩/retry垃圾/错误原文回吐
修复: https base判定; parse全判定extra形状清洗+secret键脱敏; payload exact判定零请求; list/search有界清洗; state枚举/串双认垃圾拒; login判定; 响应16MiB封顶头判定错误只留类型
守卫先红6后绿6; 窄回归26 passed --noconftest高载标注; ruff F,E9净
未验: CI终态/全量conftest/常驻旧树/Windows/真GitHub账号
存量坏行不回写不删
