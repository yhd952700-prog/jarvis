# REDTEAM-CHECK 20261227
范围: 红队残留面 security/redteam_selfcheck 运行/状态读面/发现建任务; regression-check已覆盖 evaluation/red_team 登记/回归/答案面未重做，探针先实证
真缺陷: 空checks={}擅自跑全部4项、垃圾checks崩AttributeError、检查返回裸串/字典/容器check崩、容器check/detail repr骑行进发现与任务账本、create_tasks="false"真值建任务、篡改状态文件原样回吐(秘密字段骑行前端、findings=-5/checks_run字符串、非dict原样返回、findings>0仍报ok)
修复: 新唯一权威 src/common/redteam_value.py 委托 gate_value; 空/垃圾检查集报error不假报不擅跑、检查返回值整项判定(指纹按check+detail重算)、create_tasks只认真True、状态读面白名单+计数判定+状态计数一致才报ok、额外字段丢弃; TS判定核心不动
验证: 守卫先红6后绿6; 既有redteam+regression守卫13passed1红(hypothesis本地venv缺失既有环境,探针改前同证,--noconftest高载标注终态以CI为准); ruff F,E9净
未验: CI终态/全量conftest/常驻旧树/真模型; 存量坏行不回写(删数据待Hughes批)
