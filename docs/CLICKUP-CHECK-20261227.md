# CLICKUP-CHECK 2026-12-27

ClickUp 任务适配残留核查。adapter-check 20261227 已判定
本体（connect 假连接、读面崩/骑行、写面形状、附件与
`_api_call` 应答）未重做；本批探针实证残留面，判定扩
唯一权威 `src/common/clickup_value.py`（新增
`clickup_features_or_raise`，自定义字段值清洗扩列表形状，
secret 键清洗仍委托 token_value），守卫
`tests/test_clickup_check_20261227.py` 先红 5 后绿 5。

## 真缺陷与修复（探针先实证）

1. **假值垃圾静默丢弃**：`description=[]/0`、`status=[]/0`、
   `content=[]`、`parent=[]`、`task_id=[]`、`start_id=[]`
   因真值判断被当未传照发，用户以为传了其实没传。现
   `None`/空串才省略，其余全判定 fail-closed 零调用；
   update/工时 `description=0` 同口径，空串清空照常。
2. **features 非 dict 照发**：`features="x"/123` 原样进
   载荷。现须 dict 对象（`clickup_features_or_raise`），
   `None`/`{}` 照常省略。
3. **空 id 假成功**：create/get/update 任务/清单/文件夹/
   空间、评论、清单、工时、清单项空应答返回 `id=""`
   实体读成功。现缺 id 抛 IntegrationError（connect
   同口径）；列表读面坏行保留空 id 行不崩整表（既有口径）。
4. **缓存篡改写后崩**：`_cached_tasks/_cached_lists`
   篡改非 dict 时 API 写成功后赋值崩，调用方重试致重复
   创建。现 `_cache_put` 篡改形状跳过缓存不崩。
5. **状态篡改骑行**：`get_status` 原样回吐篡改的
   username/user_id/workspace_id 容器。现全判定清洗
   （文字/非负整数/id），垃圾读空/0。
6. **自定义字段值列表 secret 未清**：值是列表时内含
   `api_key` 等 secret 键原样发送（dict 形状已清）。现
   dict/list 同走 token_value 清洗，标量照常，NaN 拒绝。

## 登记残留

- 存量坏行/坏配置不回写不删（Hughes 已批删，须备份+
  清单+CI 绿轮，本线未删数据）。
- 本机缺 requests_toolbelt，test_integrations_more 收集
  既有环境红（其 ClickUp 三测只测实例化/dataclass，
  不受本批影响）；守卫 stub 该依赖同 adapter-check 口径。

## 未验

CI 终态、全量 conftest（`--noconftest` 高载标注）、
常驻旧树、真 ClickUp 账号、Windows 真机。
