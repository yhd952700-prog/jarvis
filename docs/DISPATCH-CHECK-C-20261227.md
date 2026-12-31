# DISPATCH-CHECK-C 20261227

派活残留面续批 c。20261226（a2a 队列 + Paperclip 写面）/
b（governance 契约 + 读面）/ delegate / team 输入判定
未重做；本批查编排池/预登记/预绑定图、治理
classify_dispatch、AutoGen/AG2 派活面，探针先实证。
判定扩唯一权威 `src/common/dispatch_value.py`。

真缺陷与修复：
1. 池 hidden="false" 真值隐藏成员，跨 Space 派活门被绕过；
   容器 space_id repr（含 secret）进拒绝文案；非 dict 成员
   构造崩。现成员判定（hidden 只认真 True、id/space 判定、
   非 dict 丢弃），编排 space_id 同判定。
2. 预绑定图容器 id/description repr 落任务、裸串
   depends_on 逐字拆、垃圾 metadata/spec 崩。现 spec 判定，
   垃圾 spec 跳过、合法 spec 保留、依赖去重判定。
3. register_dispatch 垃圾 task.metadata 崩、容器
   delegation_task_id repr。现元数据非 dict 读空、id 判定。
4. classify_dispatch level 天文长度/换行原样跨 IPC，
   verdict 额外字段（含 secret）原样回吐、垃圾旗标照收。
   现 level 只认已知 token（未知读 None，核心按 internal），
   verdict 只认已知字段、旗标只认真 bool，垃圾 503。
5. AutoGen create_agent 回吐 provider api_key、容器 name
   repr；generate_response 垃圾 messages 崩/容器 content
   repr 进 prompt。AG2 同类 + capabilities secret 骑行。
   现文本/kwargs 判定，敏感键剥离，api_key 不回吐；
   with_autogen/with_ag2 不再 str() 任务、不重复传参。

验证：守卫先红 7 后绿 7 passed；回归 dispatch 三批 +
governance 契约 + orchestration v8 + team migration
44 passed，classify 子集 1 passed（--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows
真机、真 sidecar/真 provider。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
