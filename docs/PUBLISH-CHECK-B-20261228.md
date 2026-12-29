# publish-check-b 20261228

范围：发布残留新形状；publish 首批 20261227、medium 首批/b
已判定面未重做，探针只临时目录先实证全中。判定仍归唯一
权威 `src/common/publish_value.py`。24 家嘲讽按 Hughes 令
常开到变态真狠，本批还账点：数字 IP 主机骑行、错身份
应答、缓存别名毒化、errors 信封假空、图片魔数不验。

## 真缺陷与修复
1. 数字/编码主机照骑链接：十进制/十六进制/八进制/短写
   回环（2130706433、0x7f000001、0177.0.0.1、127.1）、
   百分编码 host（%65vil.example）、尾点 host
   （example.com.）此前照过 pub_url 进 canonical/读面。
   现非规范数字形/编码/尾点拒绝，规范公网点分四段保留。
2. 错身份应答照骑：get_user_by_username 查 alice 回 bob、
   get_publication 查 pub1 回 OTHER 此前照收（get_post
   同病 medium-b 已修，这两面没跟）。现身份对账拒绝，
   username 大小写折叠同人保留。
3. 缓存别名毒化：get_post/create 返回对象就是缓存对象，
   调用方改 title/tags/extra 即毒化缓存；list publications
   返回行与存储行同对象。现返回/存储副本（get_user
   副本口径同面）。
4. errors 信封假空成功：list publications/contributors
   收到 {"errors":[...]} 此前读空列表成功。现显式失败
   报错，真空 data 仍读空。
5. 图片魔数不验：脚本/任意字节声明 image/png 此前照发
   上传，upload_from_file 任意普通文件同病。现字节魔数
   须与声明类型一致（png/jpeg/gif/webp），零发送拒绝。
   medium-b 旧夹具 b"x" 配套改真 PNG 魔数，断言不降。
6. extra 数字垃圾与影子 tags：extra 里 publishedAt=-5、
   readingTime=-3、wordCount=1e14 此前照骑（主字段早已
   判定）；Café/café/CAFE 三 tag 并存。现 extra 数字按
   字段判定，tags 影子折叠去重、写面影子重复拒绝。

## 验证
守卫 tests/test_publish_check_b_20261228.py 先红 6 后绿 6；
窄回归 publish b/首批+medium 首批/b+tag-b+caption+
checksum-c 31 passed（--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净；tests 零删除。

## 残留/部署注意
存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：数字形/编码/尾点 host
链接今后读空，错身份应答报错，errors 信封报错，图片字节
与声明类型不符拒绝，影子重复 tags 写面拒绝。
如实未验：CI 终态、全量 conftest、常驻旧树、真 Medium
账号发布/上传、Windows 真机。
