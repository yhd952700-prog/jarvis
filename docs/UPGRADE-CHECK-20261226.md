# UPGRADE-CHECK 20261226

新唯一权威 `src/common/upgrade_value.py`（sha256/size/signature
判定委托 download_value）；download/version 已覆盖面未重做，
探针先实证。

## 真缺陷与修复
1. **假签名验证**：`signature_verified="false"` 真值读，自动更新
   策略门 bool() 放行未签名包；DownloadResult/ApplyResult/
   DataGuardReport/CheckResult 假值旗标原样骑行。现只有真 True。
2. **模型直构垃圾崩面/骑行**：ReleaseInfo files 垃圾崩 to_dict、
   channel banana 照收；CheckResult status 字符串崩 .value；
   ApplyResult 负计数/pruned 裸串逐字拆；DataGuardReport dict
   issue 崩。现直构全判定，枚举串归一、垃圾 ValueError；
   sha/size/signature 垃圾保留下载层既有拒绝口径，to_dict 清洗
   不骑行不假报有签名。
3. **查版间隔 NaN/inf**：env/handler/seed 间隔 NaN、inf、巨值
   照收，initial_delay NaN 崩、force="false" 真值播种。现有限
   封顶判定，force 只认真 True。
4. **通知假成功**：notify ok="false" 读已通知、dict 行原样骑行、
   channel/detail 容器 repr。现清洗行，ok 只有真 True。
5. **通道显式假值被吞**：eligible 显式 channel=""/0/False 当缺失
   推断；版本容器 str() repr 进 IPC；裁决非 True 照收。现显式
   原值进判定、版本只认文本、裁决只认真 True。

## 验证
守卫先红 6 后绿 6 passed；upgrade+download+dataguard 守卫
19 passed（--noconftest 高载如实标注，终态以 CI 为准）。
api/cli 回归 37 passed、8 红为本机缺 Go 引擎二进制环境红
（GoEngineUnavailable，既有登记，非本批引入）。ruff F,E9 净。

## 残留
存量坏行不回写（删数据待 Hughes 批）；manager/orchestrator
内部编排形状归各自批次；真升级/真签名/Windows 真机未验。
