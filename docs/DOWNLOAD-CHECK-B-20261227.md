# DOWNLOAD-CHECK-B 20261227

范围：yt-dlp 媒体下载 + 四模型下载器（本地向量/wake 小模型/KWS/
声纹）残留面；升级下载（download-check）、playwright 下载落盘、
权重下载已判定面未重做。探针只临时目录、假 yt-dlp/urlopen 先实证。
判定扩唯一权威 `src/common/download_value.py`。

## 真缺陷与修复
1. **凭据 URL 明文落日志**：`https://user:pw@host/v?token=…`
   原样进 download-log.jsonl，stderr 尾巴原样回吐。现日志剥
   userinfo/敏感查询键（普通参数保留可查），失败中性文案，
   stderr 落临时文件不进内存不回吐。
2. **新文件符号链接报 ok**：yt-dlp 产物是符号链接指目录外也读
   成功并报外部文件大小。现新文件排除符号链接。
3. **evil/超长形状**：evil str url 钩子崩 secret 外抛、十万字
   URL 照收、evil kind 等值冒充。现 exact 有界判定。
4. **可预测 temp 链接覆写**：四下载器 `.downloading`/`.zip`
   open("wb") 跟随预置符号链接覆写目录外文件（探针 victim
   被写满）。现 `open_fresh_download_file` 符号链接/非普通
   文件拒绝、旧普通文件删后 O_EXCL|O_NOFOLLOW 独占创建。
5. **流无界 + Content-Length 垃圾**：超期望大小照写满盘才校验；
   CL 垃圾 int() 崩、负数进状态。现边写边封顶（超长即停），
   CL 纯数字有界判定垃圾回出厂值。
6. **篡改状态骑行/堵死**：容器 downloaded/error 进状态响应，
   `running="false"` 真值堵死重开。现状态读面判定，只有真
   True 算运行，计数/文本 exact 有界。

## 验证
守卫先红 5 后绿 5 passed；窄回归守卫+download-check+
download-tool **14 passed**（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 yt-dlp/真模型下载、Windows 真机。
