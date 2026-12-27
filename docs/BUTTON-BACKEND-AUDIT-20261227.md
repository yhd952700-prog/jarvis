# 按钮 → 后端真调用逐键核对（b85，2026-12-27，Hughes 追问）

口径：按钮点了真调后端接口且后端真执行才算接通；接口引用存在≠真账号/真机验过。
未接通如实标注，不许假成功：演示/未连接态文案明示「未执行，不显示假成功」。

## 实测计数（本批脚本复扫）
- 前端 `/v1/*` 接口字面量 467（口径: ui2-clean/index.html 引号字面量 distinct；assets另有/v1/health真有后端） 个：437 个与 openapi.yaml 路径精确对上，
  26 个是前缀拼接（运行时拼 id，后端路径存在），4 个初查未对上：
  - `/v1/ready`、`/v1/ready/subsystems`：后端真有（health.py
    include_in_schema=False 故不在 openapi），已接通。
  - `/v1/ops/lock/set-password`、`/v1/ops/lock/clear-password`：
    **真死键**——批3独立锁密码退役删了后端路由，前端设锁/解除
    按钮还在，点了 404。本批已接通：两端点恢复，委托统一主人
    凭据（登录+解锁共用一份，不复活第二套密码库）；改密须验当前
    凭据，锁定中不能改/解除，非主人 403；openapi 同步补两路径。
    守卫 test_fe15 b85 例真跑：设→改（错当前 403）→锁→锁定中
    解除 423→解锁→错密码解除 403→解除成功，10 passed。
- 结论：467 个前端接口字面量现全部有后端路由承接，无死接口。

## 17 项「只有入口」逐项（BACKEND-FRONTEND-RECONCILE 2026-12-26）
代码层已接真后端接口；卡点是真账号/真机/正式包，未到前诚实标注，
不冒充已接通。能本批接的（上节死键）已接。
| 项 | 前端→后端 | 卡在哪 |
|---|---|---|
| 订阅登录 | 连接模型单一入口→oauth presets | 只有 ChatGPT 官方流程；Claude/Gemini 官方禁借订阅 pending；真授权待 Hughes 注册 client_id |
| 聊天渠道 24 | 渠道页→channels 接口 | 真收发待 Hughes 填 Token 授权；非官方桥真号须他点头 |
| 社媒 12 | 连接应用社媒分类→connect-apps | 真发帖待授权；X 付费待批；小红书内嵌浏览器路线未建 |
| 通知 | 铃铛/通知中心→push/inbox/alerts | 真到达待连后端+真设备 |
| 电脑控制 | 右区团队电脑→desktop-control | 真画面/接管待 Windows 真机 |
| 自动化/例行 | 例行/工作流→automation/routines | Activepieces B15 正式包门 |
| 备份/恢复 | 设置备份→backup 接口（run/restore 真调用） | 恢复演练待正式验收真机 |
| 语音 | 语音入口→voice 接口 | 真识别待后端/真机；Piper/Kokoro 本机未装已标注 |
| 实验 | 实验入口→evolution/simulation | 真跑待连后端 |
| 歌单/音乐 | 生活区→life 接口 | 真播放待连后端 |
| 电子签名 | 文档流→documents 接口 | 真签待连后端 |
| 设备 | 设置→device 接口 | 真配对/手机中继待真机 |
| 群聊 | 共享话题→threads/room | 真群聊待连后端；成员管理弱已登记 |
| 工单/账本 | 工作页→ledger/biz | 真账待连后端 |
| 唤醒/广播 | 入口→proactive/owner | 真机未验 |
| 模板真套用 | 模板库→office-templates | 已接通口径，真套用待连后端验 |
| 技能/工具真调用 | 技能 602 全试跑、工具 40 能用 | 真模型自动调用待 Hughes 连模型；caldav 待账号、translate_argos 待装已标注 |

## 假成功防线
- 未连接/演示态：操作文案明示未执行（copy offlineNoFakeSuccess），
  演示数据标「演示·本机」，不冒充后端成功。
- 成功文案只在后端确认后出现（如「后端已确认」）；失败如实报错。
- 守卫：test_beauty6_b85_dark_fresh 断言本表在位+两端点在 openapi；
  fe15 b85 例真跑设/改/锁/解锁/解除全链。
