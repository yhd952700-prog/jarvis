# PERCEPTION-CHECK 2026-12-26 感知核查登记

感知残留面核查：vision/ocr/screen-check 已覆盖的感知输入/
记录形状、OCR 引擎与隐私遮蔽面不重做。本批查 TS 裁定形状、
双引擎契约信封、WorldModel 增长、Observation 时间/状态词表、
网关多模态 HTTP 面。判定仍归 TS 核心
`sidecar/src/perception-judgement.ts`，本批只判形状（新唯一
权威 `src/common/perception_value.py`，置信度委托
`vision_value`、单行文字委托 `policy_value`）。

## 真缺陷与修复（探针先实证）
1. **裁定垃圾崩/骑行**：TS 裁定为 None/{} 时感知面
   TypeError/KeyError 裸崩；state=`BOGUS`、confidence=`"0.9"`/
   NaN/5、entity_index=True 照收骑行。现裁定先判形状
   （必需键、状态词表、置信度真数值、索引严整数、计数
   非负严整数），垃圾 fail-closed 抛 ValueError，不编造
   观察、不裸崩。combine 的 PARTIAL 是结合裁定状态、非
   Observation 状态，词表分开判。status 子行垃圾读不可用
   不崩，available/model_ready 只认真 True。
2. **WorldModel 无界/别名/倒退**：entities 无上限（事件与
   关系已封顶、实体 10050 照涨）；events() 返回活对象，
   改返回即改模型日志；旧观察把 last_seen 倒退。现实体
   封顶 10000（更新移至队尾、淘汰最旧）、events 返回副本、
   last_seen 只进不退。
3. **Observation 时间/状态**：naive 时间原样（to_dict 无
   时区）、2999 年未来时间照收；state 大小写/空白/垃圾词
   原样。现 naive 读 UTC、垃圾/远未来读现在、状态归一
   词表（NEW/UNDERSTOOD/EMPTY/NOT_IMPLEMENTED/
   ENGINE_UNAVAILABLE），垃圾读 NEW。
4. **双引擎契约信封**：响应非 mapping、error 为字符串时
   AttributeError 裸崩；ok=True 但 result 缺失/非对象读
   None 迟崩；error name/message 容器 repr 骑行进异常；
   envelope space_id list/数字 str() 化 repr；method list
   TypeError、params list 照收。现全判形状抛
   PerceptionContractError，错误文字单行有界，sidecar
   outcome 形状判定。
5. **网关多模态 HTTP 面**：modality=`IMAGE`/` image ` 被拒，
   与其他感知面归一口径分裂；不支持模态错误把十万字
   原样回显；note 无上限（两百万字照进 perceive_many）；
   filename 路径原样。现模态走 vision_value 归一、错误
   回显有界、note 上限 100000 字、filename 只留裸名、
   400 detail 有界。

## 登记残留
- 存量坏行不回写（删数据待 Hughes 批）。
- 视觉语义理解仍无真引擎（vision-check 登记不变）。

## 未验
CI 终态、全量 conftest、常驻旧树未含修复、真机摄像头/
屏幕/Windows、RapidOCR/PyAV/faster-whisper 真引擎。
