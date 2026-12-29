# medium-check-b 20261228

范围：Medium 残留新形状；medium-check 20261227 与
publish-check 已判定面未重做。探针只临时目录、假传输，
不真发。判定仍归唯一权威 src/common/publish_value.py
（secret 委托 distill、Retry-After 委托 crm、凭据委托
integration、键折叠委托 catalog，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠。

## 真缺陷与修复
1. 凭据发任意主机：evil/http/metadata/仿冒子域 base_url
   照收、Bearer 照发。现只认 https://api.medium.com/v1
   （空/无 v1 归一官方），构造+发送前复判，篡改零发送；
   token 篡改 CRLF 照进 Authorization，现复判读空零发送。
2. 空应答假成功/错缓存：create 空 data 照读成功，get_post
   空/OTHER id 照缓存顶替真帖。现 create 须真 id，get 须
   id 与请求一致才成功/进缓存，缓存命中复核 id。
3. 读面 secret/部分身份/重复/垃圾前缀：get_user_by_username
   只有 id 或 username、a/b 与 @bob 第二拼写照读，name/
   title/url 凭据查询 secret 照骑，contributors/publications
   重复行、10000 垃圾行藏真行。现双身份+规范 username，
   secret 文本读空、凭据查询/内网 URL 读空、去重、有界扫
   10 万真行封顶；get_user/publications 返回副本防别名毒化。
4. 写面 secret/canonical/垃圾 post：secret 标题/正文照发，
   metadata/localhost/凭据查询 canonical 照发，dict post
   AttributeError 崩。现发送前拒绝，post 只认 exact 类型；
   parse evil-eq format/status 崩、-0.0 照骑已修。
5. 传输：重复 JSON 键末行胜、NaN/1e999 照收、429 无视
   Retry-After 固定 60、500 reason/body secret 照骑错误、
   svg 脚本上传照发。现严格 JSON、Retry-After 委托 crm、
   错误只报码、svg 拒绝。
6. upload_from_file 目录崩/FIFO 永久挂死；__repr__ 状态
   篡改崩。现只认普通文件（非阻塞开+fstat），repr 篡改
   读 error 不崩。

## 验证
守卫 tests/test_medium_check_b_20261228.py 先红 5
（+FIFO 挂死）后绿 6；窄回归 medium b/首批+publish+
checksum 19 passed/1 skipped，tag-b 3 passed
（--noconftest 高载标注，终态 CI 为准）；
integrations_more 收集缺 requests_toolbelt 基线未跑
（如实，旧 a.com 夹具已配套改官方主机断言不降；
medium 首批空 create 夹具配套改抛错）；
ruff F,E9 本批文件净（integrations_more 既有未用
import 22 处非本批）；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮）。部署注意：非官方 base_url 今后构造拒绝，
secret 标题/正文、内网/凭据 canonical、svg 上传拒绝，
空/错 id 应答读失败。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 Medium 账号发布/上传。
