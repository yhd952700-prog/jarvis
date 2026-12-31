# 线5删旧批次 2026-12-29

真接通：POST /v1/knowledge/query 纳入 api_usage 运行时观察（精确路由，正式面 search 不计数），守卫钉死 deprecated 全观察。真跑：test_api_usage_observation 15 passed（--noconftest）。
调用方实证：ui2-workbench/ui2-clean knowledgeQuery 唯一真实调用，生成客户端一条；迁 search（hits[].text）归界面单负责人。
删除清单：安全批无（未批不删）；须 Hughes 批——界面迁移后 query 删面、R1c；R2-R4 retain 与 selfmod 正式面不报批。
