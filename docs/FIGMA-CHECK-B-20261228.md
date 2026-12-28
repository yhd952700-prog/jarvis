# FIGMA-CHECK-B 2026-12-28

Figma 残留新形状核查。adapter-check 首批/b 与
figma-check 20261227 已判定面未重做；判定仍归唯一权威
`src/common/figma_value.py`（secret 文字委托 distill
`secret_shaped`、公网 URL 委托 callback
`webhook_url_or_none`，不另立副本），守卫
`tests/test_figma_check_b_20261228.py` 先红后绿。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复（探针临时目录先实证）

1. **id 第二拼写**：`%61lice`/`&#97;lice`/`alice:ads.txt`/
   `(alice)`/`.alice`/`human:alice`/逗号/问号/`..`/全角/
   secret 形/`conin$`/`(null)` 照作 file/team/project/
   component/style/webhook/comment id 与裸名并存（crm 通用
   id 判定太宽）。现只认字母数字加 `-`/`_`（exact int 正数
   仍读十进制），secret 形拒绝。
2. **secret 文字照发照骑**：明文/拆分/编码 secret 照进评论
   message、webhook description 发送，读面 name/handle/
   message 照骑（connect 还进日志）。现写面拒绝零调用、
   读面读空；webhook passcode 本身是唯一例外且不落对象。
3. **内网 URL 读面**：metadata/loopback thumbnail/avatar
   URL 照骑。现公网判定委托 callback 权威读空。
4. **垃圾前缀藏真行**：1000 条无 id 垃圾行吃光 rows 切片
   帽、图片表同病。现有界扫描 100000 收集判定行（id/key
   身份）至上限。
5. **影子数字**：全角/阿拉伯数字、补零、填充 schemaVersion
   读真数，影子时间戳照过新鲜窗。现只认规范 ASCII。
6. **endpoint 影子主机**：整数/十六进制/八进制 loopback、
   `.local`、单标签内网主机照发 passcode。现公网判定
   委托 callback 权威，https 仍必填。
7. **err 信封新形状**：list/number/true err、errors 列表、
   影子 Err/ERROR 键、float/补零 status 读假成功。现全判
   错误信封；空 errors/ACTIVE 不受影响。
8. **params/body 第二载荷**：secret 命名键、secret 值、
   影子重复键（Geometry beside geometry）照进 query/body
   发送。现拒绝；body 只许 passcode 字段带凭据。
9. **evil/篡改**：evil str id 钩子照骑、PUA 文字照骑、
   篡改缓存/endpoint 列表崩 get_file/delete_webhook、
   webhook 重复 id 双计、他队行冒充本队。现 exact 类型、
   PUA 拒绝、篡改重建、去重、他队行跳过。

## 验证

守卫先红后绿（见 journal）；窄回归 figma 两批 +
adapter 首批/b/c + trello/clickup（`--noconftest` 高载
标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

## 残留/未验

存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：id 只认字母数字
`-`/`_`，secret 形文字拒绝发送，影子 params 键拒绝。
未验：CI 终态、全量 conftest、常驻旧树、真 Figma
账号、Windows 真机。
