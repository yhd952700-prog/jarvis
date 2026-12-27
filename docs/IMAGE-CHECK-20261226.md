# IMAGE-CHECK 2026-12-26

范围：图片残留面 `src/media/providers.py` 出图 + `src/ai/tools/media_tools.py` 图片工具；vision/multimodal/image-ref/image_batch 已覆盖面不重做。探针先实证。

真缺陷与修复（新唯一形状权威 `src/common/image_value.py`，引擎分发/clamp/fallback 判定仍归 TS 核）：
1. `media_out_dir(kind)` 穿越/绝对/容器 kind 照 mkdir 到数据目录外。现单段 token 判定，垃圾 ValueError。
2. width/height/seed bool 与浮点 int() 截断照收。现只认真整数/整数字符串/整值浮点。
3. 容器/代理字符/超长 prompt 崩 AttributeError/UnicodeEncodeError。现判定 ValueError/工具 fail 形；空 prompt 仍归 TS 门。
4. 容器 out_dir/out_path、文件当目录崩。现路径判定，工具面干净 fail。
5. `MediaImage` 直构垃圾照存。现 post-init 判定（path/engine/尺寸/format/prompt/fallback/note）。
6. Pollinations 响应：content-type 大小写、响应字节/像素无上限、真实格式与 .jpg 后缀不符。现小写判定、20MB/16M 像素封顶、后缀按真实格式。

残留：响应字节已全量入内存后才封顶（流式上限待 http 层）；存量坏行不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Pollinations 真账号/真网络。
