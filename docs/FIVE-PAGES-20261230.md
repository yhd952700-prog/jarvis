# 五页补齐 + 记忆/知识页（Hughes 2026-12-30 11:40 拍板）

形状：三区四入口不动（工作/组织架构/连接模型/设置），第五页进现有底部入口体系，不加顶层入口。
预览第三版已被 Hughes 打回（写死样例/按钮未通/数字过期），不作补齐证据；真通才算。
目录涨不算补齐，真通才算；每页真通/未通如实标。

| 页 | 真通 | 未通（欠账） |
|---|---|---|
| 连接应用 | 目录/状态机/诚实未连接标注（apps-island，/v1/connect-apps） | 真账号未连，Hughes 自己连不代连，验证通过才显已连接 |
| 技能 | 目录真落地+中文（skill-catalog 生成器，件数以生成器实时数为准不写死）；技能真调用岛真接 /v1/skills 列表/真运行/首跑审批批准拒绝/核对（skill-run-island，确认前不启动进程、未连接如实标） | 宿主页面切换待定版点头，真后端未切换 Hughes 点不到实机，文档型技能无运行入口跑不了如实标 |
| 工具 | 真活 + 文本工具入口（tool-catalog，件数以目录实时数为准不写死）；工具真运行岛真接 /v1/text-tools/catalog 实时目录/搜索/后端示例预填/真运行（tools-run-island，400/503 如实报错算不了不假装） | 宿主页面切换待定版点头，真后端未切换 Hughes 点不到实机 |
| 聊天渠道 | 聊天岛真接 /v1/channels 列表/开启/暂停/白名单加移（channels-island，未连接如实标、409 拒绝如实显）；webhook 收消息落收件箱 Hughes 看得见，自动回复按规则、超规则停问（deliver_inbound+chat_reply 后端强制） | 真账号未连（Hughes 自己配凭证+白名单才开得起来），真收发待真后端切换后实测 |
| 记忆/知识 | 后端 /v1/memory 列表/检索/改/删/导出真路由（account_memory.py） | 记忆岛真接 /v1/memory 列表/搜索/新增/改/删（memory-island，底部菜单第五项）；宿主页面切换待定版点头，claude-mem/graphify/hindsight 未真接数据，知识图谱/文档库待接 |

闭环标准：真后端切换（估计 2026-12-31 至 2027-01-02）后逐页真点真用，Hughes 点得到才算补齐。

五页外壳（batch6）：五岛统一挂 five-pages-shell，吉祥物家族读注册表唯一权威（件数不写死）、标题与诚实说明在加载/空/错/未连接/就绪全状态都在；深色跟宿主变量、手机窄屏家族换行。宿主页面切换仍待 Hughes 点头，定版不动；对照看：定版工作台形状不变，五页只进现有入口体系，点头后才合入宿主切换。

双端截图对照（batch7）：对照页 docs/five-pages-comparison-20261230.html（桌面/手机、浅/深、五页，定版不动、宿主切换等 Hughes 点头）；真截图脚本 scripts/five_pages_screenshots.py（--check 列 20 张计划、--url/--out 真拍，无浏览器 fail-closed 不假截图）。本批实测浏览器二进制装不上（磁盘配额/ENOSPC），对照页诚实标未截图，截图目检仍欠。

双端真截图（batch8）：脚本加 --executable 支持系统浏览器（不下载避配额）、对照页五节加 data-jc-five-page 标记；实测系统 Chrome 需 Hatch WebGL 策略 headless 起不来、Playwright headless shell 下载失败且 /tmp 约 33M，真截图仍 0 张如实欠。即使拍成也是对照页截图非宿主实机，宿主五岛实机截图待 Hughes 点头合入切换+真后端切换后真拍。

双端真截图（batch9）：Playwright headless shell 装 /dev/shm 内存盘（避 home 配额满与 /tmp 512M），真拍桌面 1440×900/手机 390×844×浅/深×五页共 20 张落 docs/five-pages-shots/，对照页嵌图；仍是对照页截图非宿主实机，宿主页面切换等 Hughes 点头、真后端未切换 Hughes 点不到实机，定版不动。

宿主切换对照准备（batch10）：scripts/five_pages_host_switch.py 实查宿主调用点——五岛 mount 均已导出（entry.ts），宿主 ui2-clean 目前只调 mountAppsIsland，其余四岛等点头未调；对照页加逐页宿主调用表。点头后接四岛调用，--require-all 全绿才算切换落地；定版不动、真后端未切换 Hughes 点不到实机如实欠。

宿主切换对照深化（batch11）：scripts/five_pages_host_switch.py 加查 bundle 层——四岛 mount 只在源码 entry.ts 导出，宿主 bundle 与 secondary-islands chunk 里四岛名字 0 次（只有连接应用两处都在）；对照页点头后三步改四步（先重建 islands bundle 再接调用）。--require-all 同时要求在 bundle 内且宿主已调，不假绿；定版不动、真后端未切换 Hughes 点不到实机如实欠。

宿主切换对照深化（batch12）：scripts/five_pages_host_switch.py 加查源码链——五岛岛定义→secondary-chunk 转出→secondary-loader proxy→entry 导出全齐，bundle 只是过期不是缺源码；重建命令 npm --prefix frontend run build:secondary + build:islands。--require-all 同时要求源码链齐、在 bundle 内且宿主已调，不假绿；定版不动、真后端未切换 Hughes 点不到实机如实欠。
宿主切换对照深化（batch13）：scripts/five_pages_host_switch.py 加查后端路由——五岛 /v1/connect-apps、/v1/skills、/v1/text-tools、/v1/channels、/v1/memory/entries（prefix+entries 组合）源码全齐，点头切换不点 404；--require-all 同时要求后端路由齐。路由在源码不等于真后端已切换，Hughes 点不到实机如实欠，定版不动。
宿主切换对照深化（batch14）：scripts/five_pages_host_switch.py 加查后端注册——五岛路由在 src/gateway/main.py 全部 import + include_router 注册（connect_apps/skills/text_tools/channels build_router/account_memory），不是定义了没挂载；--require-all 同时要求后端已注册。注册在源码不等于真后端已切换，Hughes 点不到实机如实欠，定版不动。
宿主切换对照深化（batch15）：scripts/five_pages_host_switch.py 加查调用契约——五岛前端实际调用路径/方法（连接应用走宿主 bridge request()、其余四岛 api() 直调）与后端 method+path 端点逐对实查全齐，不是路由挂载了但岛调错路径/方法；--require-all 同时要求调用契约齐。契约在源码不等于真后端已切换，Hughes 点不到实机如实欠，定版不动。
宿主切换对照深化（batch16）：scripts/five_pages_host_switch.py 加查鉴权头——网关只认 Bearer 头（policy require_bearer_payload，X-Jarvis-Token/Authorization，不认 cookie），连接应用走宿主 bridge 带 Authorization 鉴权头齐，其余四岛 api() 只带 same-origin 凭证、宿主 token 在闭包里四岛拿不到，鉴权头缺，点头切换后四岛会点 401，须把宿主 token/bridge request 接进四岛；--require-all 同时要求鉴权头齐。鉴权头在源码不等于真后端已切换，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch17）：scripts/five_pages_host_switch.py 加查响应形状——五岛解析的字段（data.skills/total/state/approval、data.tools/api_connected/result、data.channels、data.entries、连接应用 needs_attention）与后端返回键逐对实查全齐，不是鉴权过了 200 却因字段名对不上空页；--require-all 同时要求响应形状齐。形状在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch18）：scripts/five_pages_host_switch.py 加查请求形状——五岛 POST/PATCH 请求体字段（技能 entrypoint/params/mode、工具 text/options、聊天渠道 sender_id、记忆 text/source、连接应用 api_key/redirect_uri/disabled）与后端请求模型字段逐对实查全齐，不是路由挂载了、鉴权过了却因字段名对不上 422；--require-all 同时要求请求形状齐。形状在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch19）：scripts/five_pages_host_switch.py 加查路径编码——连接应用/技能/工具的动态路径段都过 encodeURIComponent（路径编码齐），聊天渠道把 ch.name、记忆把 en.id 裸拼进路径（路径编码缺），名字/id 带斜杠、空格或 # 就会点错路由，点头接线时须一并编码；--require-all 同时要求路径编码齐。编码在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch20）：scripts/five_pages_host_switch.py 加查错误原因——后端错误都带 detail（字符串或 {code,message}，HTTPException/deny），连接应用宿主 parseError 与技能/工具/聊天渠道 api() 都解析 body.detail 显示原因（错误原因齐），记忆 api() 只抛 HTTP 状态码不读 body（错误原因缺），失败时 Hughes 只看到裸码看不到原因，点头接线时须一并解析 detail；--require-all 同时要求错误原因齐。解析在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch21）：scripts/five_pages_host_switch.py 加查防重复点击——连接应用 busyRef、技能 busy key、工具 busy 都在请求飞行中禁用写按钮（防重复点击齐），聊天渠道与记忆 act() 没有 busy 守卫（防重复点击缺），双击记忆「记住」会重复记一条、渠道开启/白名单会发两次请求并跟刷新打架，点头接线时须一并禁用；--require-all 同时要求防重复点击齐。守卫在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch22）：scripts/five_pages_host_switch.py 加查请求超时——连接应用走宿主 bridge，request() 默认 rawFetch 15000ms AbortController 超时（请求超时齐），其余四岛 api() 的 fetch 没有 signal/超时（请求超时缺），后端挂住页面永远转圈、不出错也不能重试，点头接线时须一并加超时；--require-all 同时要求请求超时齐。超时在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch23）：scripts/five_pages_host_switch.py 加查未连接判定——四岛 load() 靠 String(e).includes("404"/"401") 分未连接/出错，但技能/工具/聊天渠道 api() 把 "HTTP <status>" 换成 body.detail.message 再抛、状态码丢失（未连接判定缺），鉴权头缺点的 401 只显示普通出错、进不了未连接态；记忆保留裸状态码判定齐（代价错误原因缺）、连接应用由宿主 live/err 快照判定齐，点头接线时须把状态码留在错误上；--require-all 同时要求未连接判定齐。判定在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch24）：scripts/five_pages_host_switch.py 加查搜索入口——连接应用/工具/记忆都有 type="search" 搜索框（搜索入口齐），技能是五页目录最长的一页却没有搜索框、聊天渠道也没有（搜索入口缺），点头切换后找一个技能只能整页往下滚，点头接线时须一并加搜索框；--require-all 同时要求搜索入口齐。搜索框在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch25）：scripts/five_pages_host_switch.py 加查截断明示——记忆页 load 只取 entries?limit=100 且不读后端返回的 has_more/count（截断明示缺），超 100 条的记忆静默看不见、没有总数也没有加载更多，Hughes 会以为贾维斯忘了；连接应用显示 totalApps+查看全部、技能/工具显示后端总数、聊天渠道整表加载不设 limit（截断明示齐），点头接线时须把 has_more 显示为总数/加载更多；--require-all 同时要求截断明示齐。明示在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch26）：scripts/five_pages_host_switch.py 加查高风险确认——连接应用撤销连接有确认弹窗、记忆删条目两步确认、工具没有破坏性写操作（高风险确认齐），技能「记住授权」长期授权一键生效紧挨「只批准这次」误点即长期放行、聊天渠道移出白名单一键踢人（高风险确认缺），点头接线时须一并加确认步；--require-all 同时要求高风险确认齐。确认在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch27）：scripts/five_pages_host_switch.py 加查成功反馈——连接应用授权结果、技能运行提示、工具运行结果都落在 role="status"（成功反馈齐），聊天渠道启用/停用与白名单增删、记忆增删改写后只静默重载列表、没有任何成功提示（成功反馈缺），Hughes 点完不知道成没成，点头接线时须一并加 role="status" 落地提示；--require-all 同时要求成功反馈齐。反馈在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch28）：scripts/five_pages_host_switch.py 加查就绪刷新——就绪态只有记忆页搜索按钮能重载当前查询（就绪刷新齐），连接应用 onRetry 只在出错页、技能/工具/聊天渠道 load 只在挂载与未连接/出错重试时跑（就绪刷新缺），渠道状态/技能审批/工具目录/连接状态停在打开那刻、外部变了看不见也没有刷新按钮，点头接线时须一并加就绪态刷新入口；--require-all 同时要求就绪刷新齐。刷新在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch29）：scripts/five_pages_host_switch.py 加查空态分因——连接应用分搜索无果/还没有已连接/没有需要处理/分类暂无，技能与聊天渠道没有搜索筛选、空只能是目录为空（空态分因齐），工具目录本身为空、没打搜索词也显示「没有匹配的工具，换个词试试」，记忆搜索没找到也显示「还没有记住的事」（空态分因缺），Hughes 分不清是贾维斯忘了还是没搜到，点头接线时须一并按因分空态；--require-all 同时要求空态分因齐。分因在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。

宿主切换对照深化（batch30）：scripts/five_pages_host_switch.py 加查旧响应不盖新——连接应用由宿主快照单向喂数据、岛内没有 fetch 可竞态（旧响应不盖新齐），其余四岛 load() 没有序号守卫（旧响应不盖新缺），记忆先搜 A 再搜 B、A 晚到把 A 的结果显示在 B 的搜索词下，写前重载晚于写后重载把旧列表复活，点头接线时须一并给每次 load 打序号、丢弃过期落地；--require-all 同时要求旧响应不盖新齐。守卫在源码不等于真后端已切换，四岛鉴权头缺+宿主调用未接等 Hughes 点头重建 bundle 接 token，Hughes 点不到实机如实欠，定版不动。
五页 preview 逐页修（batch31，reliability-11596732）：第三版 preview 不再全写死——五页各真探活只读端点（connect-apps/summary、skills/library/catalog、text-tools/catalog、channels、memory/entries），401 要鉴权/404 旧网关/连不上三种未通分开标、旧响应序号守卫不盖新页、每页刷新探活；工具页价格提取/自然日期/HTTP 头检查本地真算（node 真跑守卫 tests/test_five_pages_preview_20261231.py），PE 检查未通如实标；聊天暂停/改规则、记忆改/删标本地预览不落后端；默认打开连接应用页。实测常驻网关 health 200 mock/ready 503，四页端点 401、text-tools 404（旧版无路由），其后网关探不到 preview 如实标连不上。定版 JARVIS-工作台-真后端版.html 未覆盖（md5 47ec7cb9…不变），宿主切换仍等 Hughes 点头，真后端+鉴权未通 Hughes 点不到实机如实欠。
