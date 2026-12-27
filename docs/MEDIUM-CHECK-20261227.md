# medium-check 20261227

范围：Medium 残留面（入口 ID、图片上传、格式化助手、
状态/缓存篡改、_api_call 形状）；publish-check 已判定
读/写面未重做。探针假 _api_call、临时目录，不真发。
判定扩唯一权威 src/common/publish_value.py。

## 真缺陷与修复
1. 入口 ID 容器 str() repr（含 secret）进 URL 路径：
   username/user_id/publication_id/post_id/contributors
   现先判定，垃圾发送前拒绝、零调用；get_post
   unhashable 崩修复。
2. format_markdown/html 容器标题、裸串 tags 照收。
   现文本/tags 判定拒绝。
3. MediumUploadedImage javascript:/data: url 骑行、
   evil str 子类 strip 钩子崩 secret 外抛。现只认
   exact str + http(s) 真链接。
4. upload_image 垃圾/字符串/空/超 10MiB 数据、
   CRLF/非图片 content_type 照发请求头；响应无界读、
   垃圾 url 假成功。现发送前判定、响应 1MiB 有界、
   url 判定非空才成功。upload_from_file 容器路径崩、
   文件无界读，现路径判定 + 10MiB 有界读。
5. get_status/__repr__ 篡改 _user/_publications/
   _cached_posts 崩且 secret 骑行；create 空 id 进缓存、
   get_post 缓存篡改行照回。现精确类型判定、空 id
   不进缓存。
6. _api_call 任意 http_method/非 dict data、响应无界
   读、异常原文回吐。现方法白名单、data plain dict、
   16MiB 有界、错误只留类型名（connect/upload 同）。

## 验证
守卫 tests/test_medium_check_20261227.py 先红 3 后绿 4；
窄回归 medium+publish+caption+checksum 17 passed/
1 skipped（--noconftest 高载标注，终态 CI 为准）。
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真 Medium 账号发布/上传。
