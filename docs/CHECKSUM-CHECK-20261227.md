# checksum-check 20261227

范围：校验和残留面——Medium 图片 md5、Box sha1/etag/Content-MD5、
CLI 备份记录 checksum + verify 比较、console If-None-Match、
bundle member_checksums。hash/backup/upgrade 已判定面未重做，
探针先实证。

真缺陷与修复（新唯一权威 `src/common/checksum_value.py`，
sha256 判定委托 hash_value 不重复）：
1. MediumUploadedImage 无判定：容器 url/md5（含 secret）原样骑行，
   垃圾 md5 照收；upload 回包非 dict 崩。现 url 有界无控制字符、
   md5 只认真 32hex 归一小写、非 dict 回包走错误面。
2. Box sha1/etag 垃圾与 CRLF 原样骑行（box_text_value 放行 \r\n），
   Content-MD5 任意文本进头。现 sha1 只认真 40hex、etag 只认
   有界无控制 token/引号/弱标签、Content-MD5 只认真 base64
   （hex 同摘要归一 base64），垃圾零调用拒绝。
3. CLI 备份记录 checksum 任意文本照收、大写不归一；verify
   精确比较大写同摘要误判不符。现记录只认真 sha256 归一，
   verify 走 sha256_matches。
4. If-None-Match 容器头崩 AttributeError。现非 str 头/标签读不命中。
5. member_checksums 元组键骑行返回 dict、str 内容 hashlib 裸崩。
   现成员名有界文本、内容只认 bytes/bytearray，垃圾中性拒绝。

验证：守卫先红 5 后绿 5 passed 1 skipped（Box 本地缺
requests_toolbelt 环境，CI 终态为准）；回归 be_suggest+hash+
cli-check 18 passed 1 红为本地缺 tenacity 既有环境
（--noconftest 高载标注）；ruff F,E9 净。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Box/Medium 账号。
