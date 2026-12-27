# META-CHECK 20261226

Meta 发布适配器（meta_social_adapter）核查。social-check
已覆盖写面形状/空白 token/容器 id，本批查其未覆盖残留，
探针先实证。新唯一权威 `src/common/meta_value.py`
（通用形状委托 social_value）。

## 真缺陷与修复

1. **publish_ig_photo 消费型审批必败**：两步各 require
   同一 approval_id，默认消费门一单一次+绑 operation，
   第二步必被拒——容器已建、帖未发。现单次审批
   `meta.publish_ig_photo` 覆盖两步，内部步不再各消费；
   单独 create/publish 仍各绑自己 operation。
2. **垃圾输入/缺 token 先消费审批**：require 在校验前，
   一单一次的审批单被垃圾 message/缺凭据烧掉。现校验+
   解 id+token 预检在审批前，零消费零调用拒绝。
3. **空白 extra id 挡 vault id**：extra page_id 空白串
   真值短路，vault 有 id 也误报缺少。现回退链判定后
   回退（extra 有效时仍短路不读保管箱）。
4. **vault_path 容器 repr**：list 路径 str() 照进保管箱
   与报错。现形状判定，垃圾 fail-closed 不 repr。
5. **error 假值串误报失败 + token 回显**：HTTP 200
   `error="false"` 此前读请求失败；响应体回显 token
   原样进日志/异常。现错误体只认非空 dict，响应体与
   报错 token 脱敏。

## 验证

守卫先红 4 后绿 5 passed；回归 meta+social+s3 连接
28 passed（`--noconftest` 高载如实标注，终态以 CI
为准）；ruff F,E9 净。

## 残留/未验

存量坏行不回写（删数据待 Hughes 批）；base_url 自定义
为既有本地/测试覆盖口径未改；CI 终态、全量 conftest、
常驻旧树、真 Meta 账号未验。
