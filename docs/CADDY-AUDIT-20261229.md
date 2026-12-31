# Caddy 审计（全球巡逻第三席，2026-12-29）

对象：caddyserver/caddy，约 8.06 万星（2026-12-29 公开源快照），Go
HTTP/1-2-3 服务器与反向代理，自动 HTTPS（Let's Encrypt/ZeroSSL 公网名、
本地 CA 内网名/IP）、HTTP/3、单静态二进制。许可证 Apache-2.0（GitHub
SPDX 多源核实，LICENSE 原文逐字未验如实标注），可直接用保留声明；
本批只学设计未复制代码，未安装未运行未克隆。贸易只是其中要干的活，
不单列核心。不宣称全球审计完整——巡逻按类别续扫。

## 三堆
- 已有更强：localhost 绑定、审批门/对外必问、Space 隔离、无默认
  模型、花费上限、遥测默认关、无主人登录墙、证书判定 cert_value、
  代理/XFF 判定 proxy_value 既有面。
- 缺且值得学（已落地）：HTTPS 站点暴露准入判定
  `proxy_value.judged_https_site_exposure/https_site_may_serve`
  唯一权威——具名 Space 与主机名（通配拒）、只许注册 TLS 模式
  （acme_public/local_ca/owner_cert，明文具名拒）、公开暴露须主人
  批准、管理端只许回环（Caddy admin API 能改全配置，绝不随公网
  监听外露）、后端只许回环、HTTP 必跳 HTTPS、按需 TLS 须白名单
  （陌生人报名字就签证书不学）、续期必须托管、垃圾读 None 永不服务。
- 不学：整套 Caddy 当第二服务器/控制台权威、admin API 默认开、
  on-demand TLS 无白名单、任意插件 xcaddy 浮动构建、把本地服务
  默认公网暴露。

登记触发：真远程访问接线时——域名所有权证明、ACME 账户与速率
有界、证书到期告警、admin 端点审计日志、HTTP/3 UDP 暴露判定。

## 验证
守卫先红 ImportError 后绿 5；窄回归 caddy+langgraph+stitch
15 passed（--noconftest 标注，终态以 CI 为准）；ruff F,E9 净。
盲抽：on-demand+白名单 serve、通配主机名与明文具名拒、
admin 外露拒、垃圾 bool 读 None。
未验：LICENSE 原文逐字、CI 终态、全量 conftest、真 HTTPS
暴露接线、Windows 真机、对方运行时、Hughes 目检。

## 七帽自嘲与承诺
主人分身：今天主人远程开贾维斯还是没门；对手作者：8 万星装上
就 HTTPS，贾维斯判定还账；证据法官：窄回归不算全量；一年后
维护者：判定一处权威不双写；红队：admin 外露与按需签证书
两洞先堵；付费客户：不为判定掏钱；路边野狗：看得出没装。
承诺：真远程访问随真后端切换复核，估计 2026-12-31 至
2027-01-02 挂墙不变，本批不算还账。盲抽见上。
