# VISION-CHECK 2026-12-26 视觉核查登记

视觉/感知面 `src/ai/perception.py`（图/屏幕/视频/语音/文
感知、Observation、WorldModel、perceive_many、
multimodal_status）核查；ocr/screen/pii/leak/redaction-check
已覆盖的 OCR 引擎/隐私遮蔽面、provider/catalog 已覆盖的
模型 vision 能力旗标面不重做。entity/state/confidence/
combine 判定仍归 TS 核心 `sidecar/src/perception-judgement.ts`，
本批只判数据形状（新唯一权威 `src/common/vision_value.py`，
单行文字委托 `policy_value`、置信度委托 `ocr_value`、
深拷贝委托 `crm_value`）。

## 真缺陷与修复（探针先实证）
1. **坏图崩整单**：`ImagePerceiver`/`ScreenPerceiver` 对坏图/
   空图只接 `EngineUnavailableError`，OCR 的 `ValueError`
   原样冒泡，perceive_many 一张坏图拖垮整批（网关整单 400）。
   现坏图/空图/超限（64MB）/非字节一律该源诚实
   `ENGINE_UNAVAILABLE`、置信度 0、无假文本；memoryview
   与 bytes 同口径。坏音频/无画面轨/解不出帧的视频同口径。
2. **文本 repr 冒充理解**：`TextPerceiver.perceive(None)` 把
   `"None"` 读成 UNDERSTOOD 词数 1，list/dict/bytes 全
   `str()` 化成 repr 计数。现只认 str（bytes 解码），其余
   读空 EMPTY；perceive_many 结合文本同口径，不再出现
   `[text] b'hello world'`。
3. **关键词裸串逐字拆**：`keywords="fox"` 拆成 f/o/x，
   `[123]` 崩 `.lower()`，空关键词命中数 len+1 且成 entity。
   现裸串是一个关键词，垃圾条目跳过，空/重复去掉，
   封顶 100 个/128 字。
4. **模态形状**：`get_perceiver("IMAGE")` 落 Stub，
   `["image"]` 的 repr 进 source/provenance。现模态
   strip/lower 归一，垃圾读 `unknown` Stub，source 恒为
   干净 token；perceive_many 模态同口径。
5. **perceive_many 形状崩/无界**：items 为字符串/条目非
   dict 崩 AttributeError，条目数无界。现非列表明确
   ValueError，封顶 32 项（网关面 8 文件口径不变），
   坏条目读 unknown Stub 不拖垮整批；filename 只留裸名。
6. **Observation 直构垃圾**：id/source/entity/state 为
   list 原样骑行，timestamp 为字符串时 to_dict 崩，
   confidence NaN/5/True/"0.9" 照收，attributes/relations/
   provenance 浅别名。现直构同判定：标签单行有界、实体
   垃圾读 None、置信度真数值钳 [0,1] 垃圾读 0、容器
   有界深拷贝，to_dict 返回深拷贝不毒化本体。
7. **WorldModel 崩/别名/无界**：entity 为 list 崩
   unhashable，attributes 为 list、relations 为字符串崩，
   entities/relationships 浅拷贝嵌套别名可毒化。现
   apply 先复判（构造后篡改亦判），坏实体不入表、坏
   关系行跳过，读面深拷贝，events/relationships 封顶
   10000，非 Observation 明确 ValueError。
8. **视频/语音配置形状**：`max_frames=True` 读 1 帧、
   2.9 截断、"12" 照收，filename/language 为 list 原样
   骑行。现 max_frames 只认真整数（TS clamp 1..60 不变），
   filename 只留裸名（`../../etc/passwd` 读 `passwd`），
   language 只认标签形、垃圾回 zh。视频解码容器异常
   路径此前不关，现 finally 关；帧时间 NaN/Inf/负数跳过。
9. **状态面假值**：multimodal_status 对 available 做
   `bool()`，存量 `"false"` 会读可用。现只有真 True
   可用，engine 标签单行判定、垃圾读 None。

## 登记残留
- 视觉语义理解（画面内容而非 OCR 文字）仍无真引擎，
  VideoPerceiver 只报真读到的字、needs_review 恒真，
  不冒充语义理解；等视觉模型面接通另批。
- Observation attributes 深拷贝按 crm_value 口径截断
  （字符串 100k、列表 1000 项），超长 OCR 全文在观察
  记录里截断，原文以 OCR 结果面为准。
- 存量坏行不回写清洗（删数据待 Hughes 批）。
- RapidOCR/PyAV/faster-whisper 真引擎、真机摄像头/屏幕、
  Windows 未验；本机 venv 未装 rapidocr/av，假/坏输入
  验接线与诚实不可用面。

## 验证
守卫 `tests/test_vision_check_20261226.py` 先红 7 后绿 7；
回归见 JOURNAL-vision-check-20261226.md（`--noconftest`
高载如实标注，终态以 CI 为准）。

## 续批 b：image_batch + image_format 残留形状
判定扩唯一权威 `src/common/vision_value.py`
（space/bound/strict-int/allowed-formats）。
1. **image_batch 身份/格式 repr**：space_id 容器照绑、
   target_format 容器 repr 进错误。现判定，垃圾 space
   fail-closed、错误有界标签；旧数字 space id 兼容。
2. **images 形状崩整批**：裸串逐字拆后 AttributeError、
   dict/条目非 dict 崩。现非列表明确 ImageBatchError
   （None 空批旧契约保留），坏条目逐项 error 不拖垮。
3. **尺寸/质量强转**：max_width True 读 1、2.9 截断、
   容器 TypeError 崩；quality True 照收。现 bound 只认
   真整数/旧数字串、quality 只认真整数逐项 error。
4. **name/data 骑行**：name 容器 repr（含 token）/换行
   伪造行照出，data 非字节错误原文。现裸名判定、
   data 只认字节类、错误单行有界。
5. **allowed_formats 裸串逐字拆**："PNG" 拆 P/N/G 报
   未知，容器条目 repr（含 token）进错误，非迭代崩。
   现裸串是一个格式、垃圾条目有界 unknown。
6. **verify 假值开启**：verify="false" 照做完整性校验。
   现只有真 True。
7. **ImageProbe 直构垃圾**：容器 format/字符串宽/负高
   照存。现直构判定，格式归一大写、尺寸真正整数。

验证：守卫 `tests/test_vision_check_b_20261226.py`
先红 6 后绿 6；回归 vision+dual image_batch/format+
pillow 等价+seo image 75 passed（`--noconftest` 高载
如实标注，终态以 CI 为准）。
