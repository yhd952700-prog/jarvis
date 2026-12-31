# publish-check 20261227

范围：Medium 发布面（medium_adapter）读面/写面残留形状。
中央审批门在（无审批单零调用拒绝，前线探针实证）；
本批只修适配器形状判定，探针假 `_api_call`、临时目录，
不真发。判定唯一权威 `src/common/publish_value.py`
（文本/ID/URL 委托 social_value 不另立副本）。

## 真缺陷与修复
1. connect 假成功：容器 id/username（含 secret 形状）
   照报已连接、extra 原样骑行。现身份判定，垃圾
   id/username 报错不连接，extra 白名单清洗。
2. _parse_post_response 裸崩：垃圾 publishStatus/
   wordCount/contentFormat/license、非 dict 响应
   AttributeError。现全判定清洗，未知状态读草稿
   （绝不冒充已公开）、未知 license 读保留所有权利。
3. 容器 title/content/tags/id/authorId 原样骑行、
   裸串 tags 照收、javascript: url 骑行、NaN
   readingTime、字符串 publishedAt。现文本/ID/URL/
   tags/计数/时间全判定，extra 只留白名单字段。
4. list_user_publications 垃圾行崩整表、容器行骑行；
   get_user_by_username/get_publication 非 dict data
   崩；contributors 原样回吐含 token 行。现坏行
   跳过、信封判定、贡献者白名单清洗。
5. 写面 _build_post_payload 容器标题/内容、裸串 tags、
   字符串 notifyFollowers、javascript: canonical
   照发。现发送前判定拒绝（ValueError），枚举须
   精确类型、开关须真 bool、tags 去重封顶。

## 验证
守卫 tests/test_publish_check_20261227.py 先红 4 后绿 4；
窄回归 publish+caption+checksum 13 passed/1 skipped、
social-d 7 passed（--noconftest 高载标注，终态 CI 为准）；
test_integrations_more 收集红为 venv 缺 requests_toolbelt
既有环境。ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 Medium 账号发布。
