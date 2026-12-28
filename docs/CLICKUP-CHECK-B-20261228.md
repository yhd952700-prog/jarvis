# CLICKUP-CHECK-B 2026-12-28

ClickUp 残留新形状核查。adapter-check 首批 +
clickup-check 20261227 已判定面未重做；探针只临时目录
先实证全中。判定仍归唯一权威
`src/common/clickup_value.py`（secret 文字委托
distill_value.secret_shaped、公网 URL 委托 callback_value、
凭据委托 integration_value、secret 键清洗委托 token_value），
守卫 `tests/test_clickup_check_b_20261228.py` 先红 7 后绿 7。

## 真缺陷与修复

1. **base_url 任意主机发凭据**：evil/http/metadata 与构造后
   篡改此前照收，Authorization 发任意主机；容器凭据照进
   请求头。现只认 `https://api.clickup.com/api/v2`（空串/
   根路径归一），发送前重判定 base_url+凭据，篡改零发送。
2. **id 第二拼写**：`%61lice`/entity/`alice:ads.txt`/
   `(alice)`/`.alice`/`human:alice`/逗号/问号/`..`/全角/
   secret/`conin$`/`(null)` 照作 id 与裸名并存。现只认
   字母数字加 `-`/`_`（正整数归一文字）。
3. **secret 文字照发照骑**：明文/拆分/编码 secret 照进任务
   名、评论、自定义字段标量、附件文件名发送，读面名称/
   username 照骑。现写面拒绝零调用、读面读空。
4. **影子 kwargs 第二载荷**：`Name`/`approvalId`/`ID`/
   `Archived`/`statuses[0]` 与具名字段并存照发。现影子
   （NFKC+casefold+去分隔符）碰撞具名/approval_id/id
   或非标识键拒绝；approval_id 剥离口径不变。
5. **垃圾前缀藏真行**：rows/tags 切片帽被垃圾吃光真行全藏，
   connect teams 同病藏 workspace。现有界扫描收集判定行，
   evil dict 子类行拒绝，标签折叠去重。
6. **err 信封假成功 + 空 update**：delete/set_custom_field
   收到 `{"err": ...}` 照读 True，空 update 照发 PUT。
   现 err/error/errors 信封抛 IntegrationError，附件须
   err 无 + id，空 update 零调用拒绝。
7. **URL 读面与数字形状**：task url `javascript:`、avatar
   `file:` 照骑；全角/阿拉伯数字与前导零读 123，epoch
   1e15 远期照收，PUA 文字照收，string list 全角/大小写
   双计。现 URL 公网判定读空，数字规范 ASCII，epoch 封顶
   2100，PUA 拒绝，折叠去重。
8. **evil 子类与工时不一致**：evil str strip 钩子照骑，
   工时查询 end<start 照发，读面 start/end/duration
   不一致照骑。现 exact 类型，查询范围拒绝，读面
   end<start 读空+duration 0、duration 不超区间。
9. **应答 JSON**：重复键换 id、NaN 照骑。现严格解析拒绝
   （`clickup_json_loads`，_api_call 与附件同口径）。

## 部署注意

- 自定义 base_url 今后拒绝，须官方
  `https://api.clickup.com/api/v2`（空串默认）。
- id 只认字母数字 `-`/`_`；secret 形文字拒绝发送；
  影子 kwargs 键拒绝；空 update 拒绝。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。CI 终态、全量 conftest（`--noconftest`
高载标注）、常驻旧树、真 ClickUp 账号、Windows 真机未验。
