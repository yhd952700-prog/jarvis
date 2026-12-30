# BACKEND-CUTOVER-EXECUTABLE 2026-12-29（真切换可执行清单）

半成品不算还账：本文件是准备证据，不是切换完成。欠账到
CI全绿→pin→备份→切换常驻→工作台真后端→Hughes点得到为止。

## 触发（缺一不切）
1. ci-watch单例报公开仓最新main CI全绿链接（小批cherry-pick，
   永不merge integration、永不push --tags）。
2. pin该全绿head（不写假sha）：记录head、requirements sha256、
   Python3.12、venv依赖清单（缺tenacity/requests_toolbelt等
   隔离实测缺件须装齐或明确降级，见health-next12b探针日志）。
3. 低负载窗 + 告知Hughes。

## 备份（切换前）
- 停常驻前备份数据目录整包tar+sha256，校验可解包；
  密钥文件只进备份不进日志/仓库。
- 记录常驻旧树路径/HEAD/端口19052健康基线。

## 演练（已隔离实证2026-12-29）
- 19053 lazy开隔离数据health 200（11.25s盲抽）。
- 备份tar sha256 7dc7475e…020b，恢复到新目录health 200
  16.38s，回滚原数据health 200 16.79s。
- 启动命令见 BACKEND-CUTOVER-PREP-20261229.md §3，
  JARVIS_LAZY_ROUTES=true必开，查routes_loading=false且
  routes_failed=false、根路径200、/v1/health 200。

## 切换（CI绿后一次执行）
1. 备份（上）→停旧常驻→pin树19052启动（lazy开）→health/
   ready/routes三查→工作台连真后端逐键点→报Hughes。
2. 任一查失败立即回滚：停新、恢复备份数据、旧树19052启动、
   health复核，日志留证，不硬撑。

## 回滚判据
health非200超窗口、routes_failed=true、登录/对话/模型配置
任一不可用、数据校验失败——任一触发回滚。

## 演练工具（2026-12-29 cutover-prep-next，真工具非判定）
- `scripts/backend_cutover_rehearsal.py`（stdlib tarfile/hashlib/
  urllib）：`health --base-url --expected-commit` 健康判定
  fail-closed（非200/routes_loading/routes_failed/commit不符
  任一即回滚理由、rc1）；`backup --source --archive` 整目录
  tar.gz+sha256；`restore --archive --destination
  --expected-sha256` 校验摘要、拒路径穿越与链接。
- 隔离真跑：/tmp 数据备份 sha256 17dde404…fe3、恢复 diff 全对；
  19053 无监听时 health 判定 rc1 回滚理由两条（fail-closed 实证）；
  盲抽 seed20261229 200 组健康判定零不一致；守卫先红后绿。
- 本批未重跑网关隔离启动（venv 须按 pin 带 hash 安装、宿主满载，
  前批 health200 证据在案）；常驻19052探针000未碰。CI绿才切换，
  半成品不算还账，欠账到真切换 Hughes 点得到。

## 隔离演练真启动（2026-12-29 rehearsal-next，integration c69b9bbdd）
- 19053 lazy+隔离/tmp数据+常驻同venv只读借用(fastapi0.162.5/uvicorn0.54.0)，
  常驻19052探针000全程未碰、Hughes数据未碰、CI未绿未切换。
- 首启health200于19.6s(routes_loading=true,commit初null后补齐)，
  路由补齐loading=false/failed=false/commit=c69b9bbdd全sha，
  startup ready(elapsed85.1s)，根200 2898336B工作台，
  /v1/real-jobs/catalog 401(路由在、认证闸门)，system/health401。
- 演练工具health --expected-commit c69b9bbdd rc0 rollback_reasons=[]；
  degraded=mock+缺rouge-score/sacrebleu/tantivy(blocks_readiness=false)。
- 停网关→工具backup sha256 2c256bd8…d0a→restore校验摘要diff全对→
  恢复数据重启health200于19s、路由补齐71s、工具health rc0、
  盲抽seed20261229 /v1/startup200。演练进程已杀19053下线。
- 守卫3 passed(--noconftest标注) ruff F,E9净。半成品不算还账：
  欠CI全绿→pin→真切换19052→工作台真后端Hughes点得到。

## 切换前预检 preflight（2026-12-29 cutover-next2）
- `scripts/backend_cutover_rehearsal.py preflight [--port 19052]
  [--module X]...`：必备模块 fastapi/uvicorn/tenacity/
  rouge_score/sacrebleu/tantivy 可导入、JARVIS_LAZY_ROUTES 开、
  端口空闲、磁盘余量，任一不满足 rc1 列理由 fail-closed，
  停常驻前先跑，缺件不再启动后才 degraded 发现。
- 实证：系统 python 预检真拦 5 缺件 rc1；无 lazy rc1；
  守卫先红1后绿4 passed(--noconftest)；盲抽 seed20261229
  200 组零不一致；ruff F,E9 净。常驻19052探针000未碰。
  半成品不算还账：欠 CI 全绿→pin→preflight 绿→真切换。

## 切换后表面核查 verify（2026-12-29 cutover-next3）
- `scripts/backend_cutover_rehearsal.py verify --base-url URL`：
  根路径须200且工作台体>=100000B（防health绿而根404
  CONSOLE_NOT_BUILT、Hughes点不到）、/v1/real-jobs/catalog
  须200或401认证闸门（404=路由缺失），任一不满足rc1列
  回滚理由fail-closed。切换三查现为health+verify+逐键点。
- 实证：隔离stdlib服务根200/200000B/catalog401 rc0；
  死端口rc1两条理由；守卫先红1后绿5 passed(--noconftest)；
  盲抽seed20261229 200组零不一致；ruff F,E9净。常驻19052
  探针000未碰。半成品不算还账：欠CI全绿→pin→真切换。

## pin 核查工具（2026-12-29 cutover-next4）
- `scripts/backend_cutover_rehearsal.py pin --repo DIR
  --expected-commit SHA --requirements FILE --expected-sha256 HEX`：
  实际 git HEAD 与 pin commit、requirements sha256、Python 3.12
  任一不符 rc1 列理由 fail-closed，停常驻前与 preflight 同跑，
  切错树/requirements 漂移不再切完才发现。
- 实证：本树 HEAD+requirements 真 sha rc0；错 commit rc1；
  错 sha rc1；守卫先红1后绿6 passed(--noconftest)；盲抽
  seed20261229 200组零不一致；ruff F,E9 净。常驻19052探针
  000未碰。半成品不算还账：欠CI全绿→pin→真切换Hughes点得到。

## 一道门 gate（2026-12-29 cutover-next5）
- `gate-pre --repo --expected-commit --requirements
  --expected-sha256 [--port] [--module]...`：pin+preflight
  一道门串联，理由带 pin:/preflight: 前缀全列，任一不满足
  rc1 fail-closed，停常驻前只跑这一道，不再漏跑/错序。
- `gate-post --base-url [--expected-commit]`：health+verify
  一道门串联，理由带 health:/verify: 前缀，空才算过，
  否则回滚。切换流程收敛为 gate-pre 绿→备份→切换→
  gate-post 绿→逐键点。
- 实证：本树 HEAD+requirements 真 sha gate-pre rc0；
  错 pin+缺模块+无 lazy 三理由同列 rc1；隔离服务
  health200/根200/200000B/catalog401 gate-post rc0；
  死端口四理由 rc1；守卫先红1后绿7 passed(--noconftest)；
  盲抽 seed20261229 200组零不一致；ruff F,E9 净。
  常驻19052探针000未碰。半成品不算还账：欠CI全绿→
  gate-pre绿→真切换19052→gate-post绿→Hughes点得到。

## 备份入 gate（2026-12-29 cutover-next6）
- `gate-pre` 现串 pin+preflight+backup 三段，`--backup-archive
  --expected-backup-sha256` 必填：备份存在、sha256 对 pin、
  tar 可读非空，任一不满足 rc1 理由带 backup: 前缀
  fail-closed。备份坏/缺不再等回滚时才发现。
- 实证：守卫先红1后绿8 passed(--noconftest)；本树 HEAD+
  requirements 真 sha+隔离备份 gate-pre rc0；缺备份 rc1
  backup: 理由；盲抽 seed20261229 200组零不一致；ruff
  F,E9 净。常驻19052探针000未碰。半成品不算还账：
  欠CI全绿→gate-pre绿→真切换19052→gate-post绿→Hughes点得到。

## 当前头隔离真演练（2026-12-29 cutover-next7，integration 0f241ae04）
- 不再加门。19053 lazy+隔离/tmp数据+常驻同venv只读借用，
  常驻19052探针000全程未碰、Hughes数据未碰、CI未绿未切换。
- 首启health200于28.4s(routes_loading=true,commit=0f241ae04全sha)，
  路由补齐38.2s后loading=false/failed=false；gate-post rc0
  (health200/根200/2899168B/catalog401,rollback_reasons=[])。
- 停网关→backup sha256 ce6fce1e…9f77→restore校验摘要diff全对→
  恢复数据重启health200于14.4s、路由补齐54.5s、gate-post rc0、
  盲抽seed20261229抽中根路径200/2899168B。演练进程已杀19053下线。
- 真缺陷：停网关后TIME_WAIT约60s，gate-pre端口探测无
  SO_REUSEADDR误报port busy，会在真切换停常驻后假拦。
  preflight探测改与uvicorn同语义SO_REUSEADDR，真监听仍拦；
  守卫先红1后绿9 passed(--noconftest)，盲抽200零不一致，
  ruff F,E9净。修后gate-pre只剩缺rouge_score/sacrebleu/
  tantivy三件诚实rc1（pin/backup/端口/lazy/磁盘全过）。
- 半成品不算还账：欠CI全绿→pin→装齐三件或明示降级→
  gate-pre绿→真切换19052→gate-post绿→Hughes点得到。

## 当前头隔离真演练+备份真缺陷（2026-12-29 cutover-next9，integration 144b57a5e）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，
  常驻19052未监听未碰、Hughes数据未碰、CI未绿未切换。
- 首启health200于20s(routes_loading=true)，路由补齐约51s
  loading=false/failed=false/commit=144b57a5e全sha；
  gate-post rc0(根200/2900555B/catalog401)。
- 停网关→backup sha256 77d8f387…267e→restore diff全对→
  恢复数据重启health200+路由补齐44s、gate-post rc0。
  演练进程已杀19053下线。
- 真缺陷一：restore拒链接成员，但create_backup静默打包
  symlink，含链接的数据目录备份不可恢复、回滚时才发现；
  且archive放源内会自打包。create_backup现写前fail-closed
  拒链接与源内archive，不留半成品档案。守卫先红1后绿。
- 真缺陷二：演练日志路由注册import requests_toolbelt缺失
  降级，preflight必备清单没查它，gate-pre可放行降级venv；
  REQUIRED_MODULES补requests_toolbelt。守卫先红1后绿
  共11 passed(--noconftest)，盲抽seed20261229 200组
  备份判定零不一致，ruff F,E9净。
- gate-pre诚实rc1：tools-venv缺tenacity/rouge_score/
  sacrebleu/tantivy/requests_toolbelt五件(pin/backup/端口/
  lazy/磁盘全过)，pin venv须装齐。
- 半成品不算还账：欠CI全绿→pin→装齐五件→gate-pre绿→
  真切换19052→gate-post绿→Hughes点得到。

## 当前头隔离真演练+gate真缺陷（2026-12-29 cutover-next10，integration fad6158a2）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=fad6158a2全sha routes_loading=false/failed=false，
  gate-post rc0（根200/2900549B/catalog401）；停网关backup
  sha256 abf2ca9a…c13、restore diff全对。常驻19052探针000未碰。
- 真缺陷：assess_backup只查非空，带symlink/穿越成员的档案
  gate-pre绿、restore在回滚时才拒；现gate逐成员核可恢复性
  （链接/特殊/不安全路径全拒）。一字commit前缀「f」曾满足
  health/pin，现最短7位；gate-post --expected-commit改必填，
  无pin不许过门。守卫先红1后绿12 passed（--noconftest标注），
  盲抽seed20261229 200组commit判定零不一致，ruff F,E9净。
- gate-pre诚实rc1：系统python缺fastapi/uvicorn/rouge_score/
  sacrebleu/tantivy/requests_toolbelt六件（pin/backup/端口/
  lazy/磁盘全过），pin venv须装齐。CI绿才切换，半成品标欠账。

## 当前头隔离真演练+health/备份真缺陷（2026-12-29 cutover-next11，integration b451097ee）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200于约25s
  commit=b451097ee全sha，路由补齐后loading=false/failed=false，
  gate-post rc0（根200/2901351B/catalog401）；停网关backup
  sha256 c55a0ce6…e4f、restore diff全对。常驻19052探针000未碰。
- 真缺陷一：health判定只查routes_*为True，缺字段的旧/半注册网关
  payload可过gate-post，未知冒充补齐。现须显式False，缺字段即
  回滚理由；旧夹具配套补字段。
- 真缺陷二：create_backup打包特殊文件，FIFO会让tar.add永久阻塞
  （切换备份挂死），restore/assess本就拒特殊成员；空源造出的
  空档案assess_backup又拒。现写前fail-closed拒特殊文件与空源，
  不留半成品档案。守卫先红1后绿13 passed（--noconftest标注），
  盲抽seed20261229 200组health判定零不一致，ruff F,E9净。
- gate-pre诚实rc1：tools-venv缺tenacity/rouge_score/sacrebleu/
  tantivy/requests_toolbelt五件（pin/backup/端口/lazy/磁盘全过），
  pin venv须装齐。CI绿才切换，半成品标欠账不算还账。

## 当前头隔离真演练+health降级真缺陷（2026-12-29 cutover-next12，integration 75881c428）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200，
  commit=75881c428全sha，路由补齐loading=false/failed=false，
  根200/2902024B/catalog401；但health status=degraded（缺
  rouge_score/sacrebleu/tantivy），此前gate-post照样rc0——
  assess_health从不读status，降级网关过门，正是要换掉的常驻
  故障形态；首个守卫甚至拿degraded payload当"ok"夹具。现
  status须显式"ok"，缺失/降级即回滚理由。修后本演练gate-post
  诚实rc1，唯一理由health degraded（pin venv装齐后才可能绿）。
- 真缺陷二：pin为全sha+"garbage"后缀曾靠expected.startswith
  (actual)过门，非hex串也能自匹配。现commit须hex且7–40位。
- 停网关backup sha256 ca07522d…39b7、restore diff全对。
  gate-pre诚实rc1：tools-venv缺tenacity/rouge_score/
  sacrebleu/tantivy/requests_toolbelt五件（pin/backup/端口/
  lazy/磁盘全过），pin venv须装齐。守卫先红1后绿14 passed
  （--noconftest标注），盲抽seed20261229 200组health判定零
  不一致，ruff F,E9净。常驻19052探针000全程未碰，Hughes数据
  未碰。CI绿才切换，半成品标欠账不算还账。

## 当前头隔离真演练+模块清单/脏树真缺陷（2026-12-29 cutover-next14，integration a6f91f6f0）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=a6f91f6f0全sha，路由补齐loading=false/failed=false，
  根200/2902701B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 54ee938d…1b00、restore diff全对。常驻19052
  探针000全程未碰，Hughes数据未碰。宿主重启杀演练进程一次，
  重起完成，如实记。
- 真缺陷一：`preflight --module json`把必备模块清单整表替换，
  缺五件的venv照样rc0——正是要换掉的降级常驻形态。现
  --module只增不减（effective_modules并集），复探rc1列全五件。
- 真缺陷二：pin只核HEAD，工作树脏改动骑绿pin进切换，网关
  跑的是未pin代码。现pin/gate-pre查git status，脏树或git
  无答即fail-closed。本树gate-pre实测报dirty 2条（本批改动，
  提交后消）+缺五件，诚实rc1。
- 守卫先红1后绿15 passed（--noconftest标注），盲抽
  seed20261229 200组零不一致，ruff F,E9净。CI绿才切换，
  半成品标欠账不算还账，估计2026-12-31至2027-01-02挂墙。

## 当前头隔离真演练+空pin/无数据备份真缺陷（2026-12-29 cutover-next15，integration 536dd5e5d）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=536dd5e5d全sha，路由补齐loading=false/failed=false，
  根200/2903427B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。首跑sparse
  漏ui2-workbench根404，补检出重跑根200，如实记。停网关
  backup sha256 b30e4655…d167、restore diff全对。常驻19052
  探针000全程未碰，Hughes数据未碰。
- 真缺陷一：gate-post --expected-commit必填，但空字符串满足
  argparse且assess_health `if expected_commit:`整段跳过commit
  核查，任意在服务树过门。现空pin即回滚理由。
- 真缺陷二：只有目录成员的备份档案assess_backup放行（成员
  非空），gate-pre绿、回滚恢复空数据目录。现无文件成员即拒。
- 真缺陷三：fetch_verify根404被报成"root status 0"（HTTPError
  被通用except吞），回滚理由不说实话。现报真实状态码。
- 守卫先红后绿17 passed（--noconftest标注），盲抽
  seed20261229 200组health判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+tools-venv缺五件。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+目录备份/重复成员真缺陷（2026-12-29 cutover-next17，integration 8fb7dc89c）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=8fb7dc89c全sha，路由补齐loading=false/failed=false，
  根200/2904843B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 752a72f6…7faf、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：create_backup拒空源，但只有目录的源仍造出
  assess_backup拒的无文件档案，失败延到gate-pre。现写前拒。
- 真缺陷二：重复成员过assess_backup，restore后写覆盖先写，
  真state.db可被空第二成员覆盖，gate-pre绿、回滚恢复空。
  现assess与restore双拒重复成员。
- 真缺陷三：fetch_health吞HTTPError，503 degraded报成
  status 0（next15修fetch_verify漏health侧）。现报真实码+payload。
  非法端口99999曾OverflowError崩preflight，现fail-closed理由。
- 守卫先红1后绿18 passed（--noconftest标注），盲抽
  seed20261229 200组health判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+tools-venv缺五件。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+规范化重复/备份链接/port0真缺陷（2026-12-29 cutover-next18，integration e8c2e2503）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=e8c2e2503全sha，路由补齐loading=false/failed=false，
  根200/2905547B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 6b78d8e9…f24、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：重复成员判定用原始名，"state.db"+"./state.db"
  （或"a//state.db"）过assess_backup，restore空第二份覆盖
  真数据，gate-pre绿、回滚恢复空。现规范化后双拒。
- 真缺陷二：备份档案路径是链进源目录的symlink时，
  tarfile.open跟链截断源文件，"备份"把state.db写成gzip。
  现写前拒symlink、硬链接同文件、别名内路径。
- 真缺陷三：port=0整段跳过bind探针，gate-pre --port 0
  不查切换端口就过preflight（旧夹具还拿它当跳过用）。
  现0即out of range，夹具改真空闲端口19053。
- 守卫先红1后绿19 passed（--noconftest标注），盲抽
  seed20261229 200组规范化重复判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+tools-venv缺五件。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+点名模块崩溃/FIFO档案挂死真缺陷（2026-12-29 cutover-next19，integration 8a0d41272）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=8a0d41272全sha，路由补齐loading=false/failed=false，
  根200/2906231B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 56f510c5…475c、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：find_spec("missing_pkg.sub")抛
  ModuleNotFoundError而非返回None，preflight/gate-pre崩
  traceback一条理由都不列。现异常即missing module理由。
- 真缺陷二：备份档案路径已存在且是FIFO时tarfile.open
  永久阻塞，切换备份挂死不 fail-closed（源侧FIFO早已拒，
  档案侧漏了）；目录档案同理崩。现写前拒非普通文件。
- 真缺陷三：restore对FIFO档案先sha256永久阻塞、目标是
  已存在文件崩FileExistsError。现双拒 fail-closed。
- 守卫先红1后绿20 passed（--noconftest标注），盲抽
  seed20261229 200组模块判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+tools-venv缺五件。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+非空恢复/大小写碰撞真缺陷（2026-12-29 cutover-next20，integration ed8e3f53b）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=ed8e3f53b全sha，路由补齐loading=false/failed=false，
  根200/2906954B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 b6fe6b88…f81、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：restore进非空目录，旧文件残留——失败切换的
  state.db-wal挨着恢复的state.db，回滚时新树写重演到旧库。
  现非空目标写前拒。
- 真缺陷二：成员重复判定认大小写/NFC原样，"State.db"+
  "state.db"、组合/分解重音在Linux是两文件、Windows/macOS
  回滚目标是同一文件，空第二份覆盖真数据。现_member_key
  NFC+casefold，assess/restore双拒，create_backup源内碰撞
  同拒不延后。
- 真缺陷三：fetch_health/fetch_verify无界read()，坏网关
  巨型响应把gate OOM而非fail-closed列理由。现封顶读
  （health 1MB、根64MB）。
- 守卫先红1后绿21 passed（--noconftest标注），盲抽
  seed20261229 200组碰撞判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+tools-venv缺五件。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+非原子备份/点成员/恢复空间真缺陷（2026-12-29 cutover-next21，integration 1c8c85d66）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=1c8c85d66全sha，路由补齐loading=false/failed=false，
  根200/2907601B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 075db31b…a27b、restore diff全对。常驻19052
  探针200→收尾000（自身抖动）全程未碰，Hughes数据未碰。
- 真缺陷一：create_backup原地覆盖，写一半失败（磁盘满/
  不可读）毁掉上一份已验证档案——唯一回滚副本。现临时
  同级文件+fsync+os.replace原子发布，失败旧字节 intact
  且不留临时文件。
- 真缺陷二：文件成员"."/"a/."过assess_backup（gate-pre绿）
  却在restore崩IsADirectoryError；反斜杠重复"a/b"+"a\b"
  与"..\evil"在Windows回滚目标同文件/穿越、Linux看是
  无害名。现_member_key认反斜杠分隔、_member_unsafe
  assess/restore双拒。
- 真缺陷三：restore无解压体积对剩余空间预检，磁盘满
  中途留半成品目录、非空拒又使重试不可能。现写前拒。
- 守卫先红1后绿22 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore一致零不一致，ruff
  F,E9净。gate-pre诚实rc1：dirty2（本批改动）+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+源内备份绕过/Windows名真缺陷（2026-12-29 cutover-next22，integration 491ca2643）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=491ca2643全sha，路由补齐loading=false/failed=false，
  根200/2908577B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 aecdad66…bc13、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：档案路径经不存在目录+".."（nope/../data/）
  落进源内，_resolve_partial保留".."字面、源内拒绝不触发，
  备份把自己写进正在打包的数据目录。现余段字面折叠。
- 真缺陷二：Windows逐段剥尾点/尾空格，"state.db"+"state.db."
  过assess（gate-pre绿）、空第二份在Windows回滚覆盖真数据；
  保留设备名CON/aux.txt/a/NUL与驱动相对"C:evil"同样放行。
  现_member_key逐段剥尾、_member_unsafe双拒，create_backup
  源内保留名同拒不延后。
- 真缺陷三：原子发布只fsync临时文件不fsync父目录，rename
  后崩溃可丢目录项、连同唯一已验证回滚档案。现父目录
  fsync（平台拒绝时best-effort）。
- 守卫先红1后绿23 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore一致零不一致，ruff
  F,E9净。gate-pre诚实rc1：dirty2（本批改动）+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+父文件冲突/Windows非法名真缺陷（2026-12-29 cutover-next23，integration b0fb566ef）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=b0fb566ef全sha，路由补齐loading=false/failed=false，
  根200/2909343B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 dbcb2ec3…92fb3、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：文件成员是另一成员父级（"a"+"a/b.txt"任一序）
  过assess_backup（gate-pre绿），restore中途崩
  NotADirectory/IsADirectory留半成品目录、非空拒使重试
  不可能。现_member_conflicts assess/restore写前双拒。
- 真缺陷二：Windows非法名"state.db:evil"（NTFS备用数据流）
  与<>"|?*/控制字符过assess，Windows回滚数据落流里或建
  不出；create_backup源内同名照样打包。现_member_unsafe
  双拒、源内同拒不延后。
- 真缺陷三：>255字节组件过assess，restore死
  ENAMETOOLONG。现同拒。
- 守卫先红1后绿24 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore一致零不一致，ruff
  F,E9净。gate-pre诚实rc1：dirty2（本批改动）+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+保留名变体/孤代理/长路径/残留socket真缺陷（2026-12-29 cutover-next24，integration f8fbbc9d7）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=f8fbbc9d7全sha，路由补齐loading=false/failed=false，
  根200/2909343B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 a6d7cdd8…b48f、restore diff全对（除残留
  socket）。常驻19052探针200全程未碰，Hughes数据未碰。
- 真缺陷一：COM0/LPT0、CONIN$/CONOUT$、上标COM¹/LPT²等
  Windows设备名变体过assess（gate-pre绿），Windows回滚
  建不出/落设备。现_part_reserved双拒，create_backup改走
  同一_member_unsafe检查（手抄子集正是漏项根因）。
- 真缺陷二：孤代理（非法UTF-8）成员名过assess，Linux恢复
  成网关找不到的乱名、Windows建不出；>240字符成员路径
  过assess，Windows MAX_PATH下回滚ENAMETOOLONG。现双拒。
- 真缺陷三：停掉的隔离网关在数据目录留
  config/local_proof.sock，create_backup把整份备份拒掉，
  回滚副本根本造不出。socket是无持久数据的运行时残留、
  启动重建，现打包跳过（档案内socket成员restore仍拒）。
- 守卫先红2后绿26 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore一致零不一致，ruff
  F,E9净。gate-pre诚实rc1：dirty2（本批改动）+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+sparse/ignored代码/父路径真缺陷（2026-12-29 cutover-next25，integration de73e3bd6）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=de73e3bd6全sha，路由补齐loading=false/failed=false，
  根200/2910080B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 2c180526…c98d、restore diff全对。常驻19052
  演练中探针200、收尾000（自身抖动/停演练进程波及未明，
  如实记），Hughes数据未碰。
- 真缺陷一：sparse worktree有8357个skip-worktree文件不在盘，
  git status干净、HEAD合pin，pin照样过——网关跑不完整树，
  要到切换后gate-post根404才发现。现pin/gate-pre查
  ls-files -t的S项，sparse即拒；本树gate-pre实测报8357。
- 真缺陷二：ignored代码骑pin不可见——ignored的src/*.so在
  import时压过tracked的.py、根.env是加载配置，porcelain
  全看不见。现查ignored代码（src/sidecar/scripts/
  ui2-workbench与根，__pycache__/node_modules/venv除外）。
- 真缺陷三：archive/destination父路径是文件时mkdir崩
  FileExists/NotADirectory traceback，broken-symlink
  destination误报"unsafe path in backup"。现写前
  fail-closed ValueError。
- 守卫先红1后绿27 passed（--noconftest标注），盲抽
  seed20261229 200组pin判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse8357+
  tools-venv缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+assume-unchanged/IPv6/ignored后缀真缺陷（2026-12-29 cutover-next26，integration 68680d1e8）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=68680d1e8全sha，路由补齐loading=false/failed=false，
  根200/2910080B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 8dc4b1b2…b04c、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：--assume-unchanged把改过的tracked文件藏起，
  status干净、ls-files -t仍"H"（只有-v小写），pin照过——
  网关跑未pin代码。现ls-files -v查S+小写双拒。
- 真缺陷二：IPv6-only监听过IPv4-only bind探针，preflight绿、
  停常驻后新网关才绑不上。现双回环探针，缺族不算busy。
- 真缺陷三：ignored src/evil.PY/.dll/config.json骑pin不可见
  （后缀大小写敏感且无原生/配置后缀）。现大小写不敏感+
  dll/dylib/pth/json/yaml/toml/ini/cfg/conf/env/sh/ps1/bat/cmd。
- 守卫先红1后绿28 passed（--noconftest标注），盲抽
  seed20261229 200组pin判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse8365+
  tools-venv缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+特殊成员/假模块/env口径真缺陷（2026-12-29 cutover-next27，integration ea1149f06）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=ea1149f06全sha，路由补齐loading=false/failed=false，
  根200/2910975B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded（pin venv装齐后才可能绿）。停网关
  backup sha256 2b349331…51cf2、restore diff全对。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：restore只预检链接/不安全名，特殊成员（FIFO）
  在好文件之后中途崩SpecialFileError，留半成品目录、
  非空拒使重试不可能。现写前拒，与assess_backup一致。
- 真缺陷二：preflight只find_spec，命名空间包（无loader）
  与__init__抛错的包都过，gate-pre能绿一个开机降级的venv。
  现loader为空判缺失、真import判不可导入。
- 真缺陷三：preflight的JARVIS_LAZY_ROUTES解析与网关不一致
  （不strip、无"on"），正确设置被误拒。现与网关同口径。
- 守卫先红1后绿29 passed（--noconftest标注），盲抽
  seed20261229 200组env判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse11528+
  tools-venv缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+ignored字节码/Windows改名件/SystemExit真缺陷（2026-12-29 cutover-next29，integration 4cb70fcf5）
- 不再加门。19053 lazy+隔离/tmp数据+tools-venv，health200
  commit=4cb70fcf5全sha，路由补齐loading=false/failed=false，
  根200/2911870B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded。停网关backup sha256 f2022c0a…86c5、
  restore diff全对。常驻19052探针200全程未碰，Hughes数据未碰。
- 真缺陷一：ignored代码漏检——src/evil.pyc（无源导入）、
  src/.env、src无后缀二进制、根ignored包目录全过后缀清单，
  pin照绿、网关照载。现代码根下ignored条目全计、根包目录
  查.py/.pyc、.pyc/.pyo入后缀清单。
- 真缺陷二：单个Windows改名件过assess——"state.db."/
  "state.db "/"a\b.txt"/"a /b.txt"在Windows回滚目标被剥尾/
  变分隔，落盘路径与网关预期不同。现反斜杠与尾点/尾空格
  组件一律unsafe，create_backup同查不打包。
- 真缺陷三：模块import抛SystemExit崩preflight无理由清单
  （SystemExit非Exception）。现find_spec/import双捕获，
  fail-closed列unimportable。
- 守卫先红1后绿30 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse3683+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/requests_toolbelt
  五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+损坏gzip/嵌套ignored包/不可读目录真缺陷（2026-12-29 cutover-next30，integration 2781cc874）
- 不再加门。19053 lazy+隔离数据+tools-venv，health200
  commit=2781cc874全sha，路由补齐loading=false/failed=false，
  根200/2911870B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded。停网关backup sha256 67b3f8fb…b358、
  restore diff全对。常驻19052探针200全程未碰，Hughes数据未碰。
- 真缺陷一：压缩流翻一字节，assess放行（tar头完好、
  tarfile不读gzip CRC尾），restore静默写坏数据。现assess/
  restore先整流验CRC，损坏写前拒。
- 真缺陷二：ignored根包只查直接子文件，pkg/sub/evil.py
  骑pin不可见。现递归查.py/.pyc。
- 真缺陷三：不可读子目录被rglob静默跳过，备份看似完整、
  回滚丢数据。现os.walk onerror拒整份备份。
- 守卫先红1后绿31 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse11491+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/requests_toolbelt
  五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+硬链接备份/ignored扩展模块/socket符号链接真缺陷（2026-12-29 cutover-next31，integration 137b1c7fa）
- 不再加门。19053 lazy+隔离数据+tools-venv，health200
  commit=137b1c7fa全sha，路由补齐loading=false/failed=false，
  根200/2911870B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded。停网关backup sha256 d1e5581d…b6c0、
  restore diff全对。常驻19052探针200全程未碰，Hughes数据未碰。
- 真缺陷一：源内硬链接文件被tarfile存成hardlink成员，
  assess/restore拒收——create_backup静默造出不可恢复备份，
  回滚时才发现。现硬链接文件按普通成员写自身字节。
- 真缺陷二：ignored根包只查.py/.pyc，pkg/evil.so与
  sub/evil.pth骑pin不可见，根上照样可加载。现递归查
  全部代码后缀与.env。
- 真缺陷三：指向socket的符号链接被socket跳过逻辑静默
  丢弃（is_socket跟随链接），不走链接拒收。现只跳过
  非链接的真socket，链接一律拒。
- 守卫先红1后绿32 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse11477+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/requests_toolbelt
  五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+HOST/PORT环境/截断restore/备份空间真缺陷（2026-12-29 cutover-next32，integration c4469d419）
- 不再加门。19053 lazy+隔离数据+tools-venv，health200
  commit=c4469d419全sha，路由补齐loading=false/failed=false，
  根200/2912509B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded。停网关backup sha256 9ac89313…a416d、
  restore diff全对（仅残留socket按设计跳过）。常驻19052
  探针200全程未碰，Hughes数据未碰。
- 真缺陷一：preflight完全不查HOST/PORT环境——HOST垃圾
  网关开机SystemExit、PORT与探针口不一致绑错口、
  HOST=0.0.0.0时LAN-only监听过回环探针而wildcard bind
  失败。现校验HOST/PORT并按绑定地址探针（不回显HOST值）。
- 真缺陷二：截断成员备份restore抛tarfile.ReadError
  traceback而非fail-closed拒收。现统一ValueError拒收。
- 真缺陷三：assess_backup不比解压总量与空闲空间，
  gate-pre绿、回滚extract才ENOSPC。现assess即拒。
- 守卫先红1后绿33 passed（--noconftest标注），盲抽
  seed20261229 200组assess/restore零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse3683+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/requests_toolbelt
  五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+PORT影子拼写/HOST数字域名/SHA大小写真缺陷（2026-12-29 cutover-next33，integration a6720c7b2）
- 不再加门。19053 lazy+隔离数据+tools-venv，health200
  commit=a6720c7b2全sha，路由补齐loading=false/failed=false，
  根200/2912509B/catalog401；status=degraded，gate-post诚实
  rc1唯一理由degraded。停网关backup sha256 cf79aa9a…e106、
  restore diff全对。Hughes数据未碰；常驻19052探针曾200、
  收尾000（自身抖动/停演练波及未明，如实记）。
- 真缺陷一：PORT影子拼写（+19052/019052/19_052/全角数字）
  int()全过preflight，网关bind判定全拒SystemExit。现只认
  规范ASCII数字拼写。
- 真缺陷二：HOST数字非规范（999.1.1.1/127.1）过标签检查、
  域名（example.com）从不按解析地址探针，网关开机才拒/
  绑不上。现数字HOST须规范、域名解析后逐地址探针、
  不可解析fail-closed，标签须ASCII。
- 真缺陷三：SHA钉大写/带空白被误判mismatch，gate-pre与
  回滚restore同病。现统一strip+小写+64位hex核验。
- 守卫先红1后绿34 passed（--noconftest标注），盲抽
  seed20261229 200组PORT/SHA判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse3683+tools-venv
  缺tenacity/rouge_score/sacrebleu/tantivy/requests_toolbelt
  五件，pin venv须装齐、切换树须完整检出。
  CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙。

## 当前头隔离真演练+启动定式env真缺陷（2026-12-29 cutover-next34，integration ba2c3533d）
- 不再加门，先清库存。19053 lazy+隔离数据+tools-venv，
  定式env（HOST=127.0.0.1 PORT=19053 AUTO_SWITCH=0），
  health200 commit=ba2c3533d全sha，路由补齐
  loading=false/failed=false，根200/2913617B/catalog401；
  status=degraded，gate-post诚实rc1唯一理由degraded。
  停网关backup sha256 088b4853…fec1、restore diff全对。
  常驻19052探针200未碰，Hughes数据未碰。
- 真缺陷一：PORT未设preflight全绿，网关默认绑8080，
  停常驻后Hughes点19052是死的。现PORT必须显式等于
  探针口（规范拼写）。
- 真缺陷二：JARVIS_PORT_AUTO_SWITCH默认开preflight不查，
  忙口竞态网关顺延到别的口。现必须显式关（定式=0）。
- 真缺陷三：HOST=0.0.0.0/局域网地址preflight全绿，
  切换网关对外暴露；HOST=127.0.0.2从不探自身地址，
  那里有监听也全绿、停常驻后bind才失败。现HOST必须
  回环（域名解析须全回环）且探确切地址。
- 守卫先红1后绿35 passed（--noconftest标注），盲抽
  seed20261229 200组env判定零不一致，ruff F,E9净。
  gate-pre诚实rc1：dirty2（本批改动）+sparse3683+
  tools-venv缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件+19052常驻占用（停前预期），
  pin venv须装齐、切换树须完整检出。
- CI绿才切换，半成品标欠账不算还账，估计2026-12-31至
  2027-01-02挂墙（估计）。

## 当前头隔离真演练+影子env真缺陷（2026-12-29 cutover-next35，integration 74296ffed）
- 不再加门，先清库存。19053 lazy+隔离数据+tools-venv，
  定式env（HOST=127.0.0.1 PORT=19053 AUTO_SWITCH=0
  REMOTE_MODE=off DATA_DIR绝对隔离目录），health200
  commit=74296ffed全sha，路由补齐loading=false/
  failed=false，根200/2914355B/catalog401；status=
  degraded，gate-post诚实rc1唯一理由degraded。停网关
  backup sha256 a988d02b…6649、restore diff全对。
  常驻19052探针200未碰，Hughes数据未碰。
- 真缺陷一：JARVIS_REMOTE_MODE=tailscale preflight全绿，
  网关把回环HOST改绑0.0.0.0对外暴露；未设落持久化设置。
  现必须显式off。
- 真缺陷二：JARVIS_TRUSTED_HOSTS设了无回环条目preflight
  全绿，切换后回环请求全400。现设了必须含回环条目。
- 真缺陷三：JARVIS_DATA_DIR相对/非目录preflight全绿，
  数据落cwd相关或空处。现设了必须绝对已存在目录。
- 守卫先红1后绿36 passed（--noconftest标注，basetemp
  缩短避AF_UNIX路径过长），盲抽seed20261229 200组
  影子env判定零不一致，ruff F,E9净。gate-pre诚实rc1：
  dirty2（本批改动）+sparse11421+ignored .tmp/+
  tools-venv缺tenacity/rouge_score/sacrebleu/tantivy/
  requests_toolbelt五件+19052常驻占用（停前预期），
  pin venv须装齐、切换树须完整检出。
- 还账第2条真后端没接：判定/计划/演练不算还，真切换
  才算。CI绿后pin→备份→真切换→工作台真同步，
  localStorage586不再数据老家、Hughes点得到真数据，
  估计2026-12-31至2027-01-02（估计）。半成品标欠账。

## 当前头隔离真演练+影子env真缺陷（2026-12-29 cutover-next36，integration 061819ba5）
- 不再加门，先清库存。19053 lazy+隔离数据+tools-venv，
  定式env（HOST=127.0.0.1 PORT=19053 AUTO_SWITCH=0
  REMOTE_MODE=off DATA_DIR绝对隔离目录），health200
  commit=061819ba5全sha，路由补齐loading=false/
  failed=false，根200/2914355B/catalog401/docs404；
  status=degraded，gate-post诚实rc1唯一理由degraded。
  停网关backup sha256 f4fb8608…491e、restore diff全对。
  常驻19052探针200未碰，Hughes数据未碰。
- 真缺陷一：JARVIS_DEMO_SEED=1 preflight全绿，演示/
  假数据种子混入真后端。现精确"1"拒绝（" 1"/"true"
  网关本身读作关，不误拒）。
- 真缺陷二：APP_ENV=development/testing preflight全绿，
  加载开发/测试配置覆盖且开/docs+/redoc+/openapi.json。
  现拒绝；APP_ENV=production不误拒。
- 真缺陷三：JARVIS_HTTP_DOCS真值preflight全绿，单独开
  路由侦察面。现真值拒绝、关词不误拒。
- 守卫先红1后绿37 passed（--noconftest标注，短
  basetemp避AF_UNIX路径过长），盲抽seed20261229 200组
  影子env判定零不一致，ruff F,E9净。pin venv须装齐
  缺件（degraded根因）、切换树须完整检出。
- 还账第2条真后端没接：判定/计划/演练不算还，真切换
  才算。CI绿后pin→备份→真切换→工作台真同步，
  localStorage586不再数据老家、Hughes点得到真数据，
  估计2026-12-31至2027-01-02（估计）。半成品标欠账。

## next37 安全降级影子env（2026-12-29）
- 真缺陷一：JARVIS_SECRET_DEV_EPHEMERAL真值preflight
  全绿，密钥存储降级为dev内存明文后端，重启即丢。
  现按secret_env_flag真值表1/true/yes/on拒绝，
  enabled/0不误拒。
- 真缺陷二：JARVIS_UPGRADE_ALLOW_UNSIGNED真值全绿，
  未签名升级包可应用。现按update-policy同一真值表
  拒绝，enabled/off不误拒。
- 真缺陷三：JARVIS_API_DEBUG_ALLOWLIST非空全绿，
  武装tech-ops api-debug执行面。现非空条目拒绝，
  纯逗号/空格不误拒。值永不回显。
- 守卫先红1后绿38 passed（--noconftest标注），盲抽
  seed20261229 200组影子env零不一致，ruff新增0
  （存量19在旧行）。常驻19052探针200未碰。
- 还账第2条未还：CI绿才切换，估计2026-12-31至
  2027-01-02（估计）。另JARVIS_ENV/ENVIRONMENT/
  LIUHAO_ENV=development亦全绿，留下一批。

## next38 姿态别名影子env（2026-12-29）
- 真缺陷：JARVIS_ENV/LIUHAO_ENV/ENVIRONMENT=
  development（posture.py POSTURE_ENV_VARS）preflight
  全绿，解析为确定非生产姿态，secret-store/JWT/vault
  安全分支在真后端走dev路径。APP_ENV此前只拒
  development/testing，staging/dev拼写同降级。
- 现四别名任一显式声明非生产（非空且非
  production/prod）全拒，高优先级production不赦免
  低优先级非生产（其他读者独立 consult 别名）；
  空白/未设保持配方形状不加新门，production/prod/
  大小写空格不误拒。值永不回显。
- 守卫先红1后绿39 passed（--noconftest标注，短
  TMPDIR避AF_UNIX路径过长），盲抽seed20261229 200组
  影子env零不一致，ruff新增0（存量19旧行）。
  常驻19052探针200未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next39 mock影子env（2026-12-29）
- 真缺陷：JARVIS_MOCK_METERING=1（精确"1"，
  src/cost/metering.py）preflight全绿，假用量可写进
  真成本账本；JARVIS_EMBEDDING_PROVIDER=mock
  （strip+lower，src/knowledge/embedding.py）建mock
  向量或知识降级；JARVIS_KNOWLEDGE_ALLOW_MOCK真值
  （1/true/yes/on）是mock第二把钥匙。
- 现三者全拒，照各读者解析镜像，off-shape邻居
  （"true"/" 1"计量、auto/local向量、"enabled"）
  不误拒。值永不回显。
- 守卫先红1后绿40 passed（--noconftest标注），
  盲抽seed20261229 200组零不一致，ruff新增0
  （存量19旧行）。常驻19052未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next40 武装影子env（2026-12-29）
- 真缺陷：JARVIS_TEST_FAULT_FILE设值
  （src/tasks/reminder_notify.py maybe_test_crash）
  preflight全绿，提醒投递卡120秒后os._exit(98)
  杀真后端；JARVIS_OPENCLAW_TOOL_EXECUTE真值
  （truthy_in 1/true/on/yes，
  src/dual_engine/host_tool_execute.py）武装宿主
  工具执行；JARVIS_RESTORE_ALLOW_NEW_KEY真值
  （同表，src/upgrade/backups.py）恢复可铸新
  主密钥，存的秘密解不开。
- 现三者全拒，照各读者解析镜像，off-shape邻居
  （空白故障文件、"enabled"/"2"/"off"）不误拒。
  值永不回显。
- 守卫先红1后绿41 passed（--noconftest标注，短
  TMPDIR避AF_UNIX路径过长），盲抽seed40 200组
  零不一致，ruff新增0（存量19旧行）。
  常驻19052未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next41 武装影子env（2026-12-29）
- 真缺陷：JARVIS_ALLOW_SIMULATED_EXECUTION真值
  （truthy_in 1/true/yes/on，src/kernels/execution）
  preflight全绿，未接线内核可把模拟成功报完成；
  JARVIS_ALLOW_DATA_DOWNGRADE真值（同表，
  src/upgrade/startup_guard，LIUHAO_旧名回退）
  新后端可在新schema数据上降级启动接受能力损失；
  JARVIS_ALLOW_REMOTE_RECOVERY真值（同表，
  src/gateway/recovery_handoff）武装非本机恢复。
- 现三者全拒（含旧名回退、新名遮蔽旧名），照各
  读者解析镜像，off-shape邻居（"enabled"/"2"/
  "off"/"no"）不误拒。值永不回显。
- 守卫先红1后绿42 passed（--noconftest标注），
  盲抽seed41 200组零不一致，ruff新增0（存量19）。
  常驻19052未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next42 武装影子env（2026-12-29）
- 真缺陷：JARVIS_ALLOW_REMOTE_BACKUP_EXPORT真值
  （env_flag唯一权威，TS bool词表
  1/true/yes/on/enable/enabled+数值1拼写，
  src/gateway/account_backup.py
  remote_export_enabled）preflight全绿，
  非本机备份导出武装随切换上真后端。
- 现全拒，照读者词表镜像，off-shape邻居
  （"0"/"off"/"2"/"garbage"）不误拒。值永不回显。
- 守卫先红1后绿43 passed（--noconftest标注），
  盲抽seed42 200组零不一致，ruff新增0（存量19）。
  常驻19052未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next43 武装影子env（2026-12-29）
- 真缺陷：JARVIS_MCP_ADAPTER_ENABLED真值
  （env_flag唯一权威，默认False，
  src/adapters/mcp/mcp_adapter.py
  is_adapter_enabled）preflight全绿，聊天/网关
  MCP面真连接、stdio传输执行配置命令字符串
  随切换上真后端；JARVIS_MCP_STDIO_
  ALLOWED_COMMANDS整表替换默认stdio命令
  白名单（sh/bash/curl实测全绿）。
- 现两者全拒：适配器照env_flag词表镜像
  （抽_env_flag_on唯一helper与next42共用），
  白名单覆盖须空（空/空白名读者回退默认
  不误拒），off-shape邻居（"0"/"off"/"2"/
  "garbage"）不误拒。值永不回显。
- 守卫先红1后绿44 passed（--noconftest标注；
  长TMPDIR两socket假红，短TMPDIR复跑绿），
  盲抽seed43 200组零不一致，ruff新增0
  （存量19）。常驻19052未碰，Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。

## next44 反向影子env（2026-12-29）
- 真缺陷：JARVIS_TRUSTED_LAUNCH未设/关
  （env_flag唯一权威，默认False，
  src/gateway/local_proof.py trusted_launch）
  preflight全绿[]，真后端以开发模式启动：
  首次注册不要求桌面端一次性证明、同用户
  对端校验跳过，本机任何进程可抢先注册
  根账号。桌面壳启动时设=1
  （src/desktop/service.py），切换配方漏了它。
- 现必须显式开：照env_flag词表镜像
  （_env_flag_on唯一helper），开拼写
  enable/enabled/1.0/+1放行，关形邻居
  （未设/"0"/"off"/"2"/"garbage"）全拒。
  值永不回显。既有守卫recipe同批补=1。
- 守卫先红1后绿45 passed（--noconftest标注；
  长TMPDIR两socket假红，短TMPDIR复跑绿），
  盲抽seed44 200组与env_flag读者零不一致，
  ruff新增0（存量19）。常驻19052未碰，
  Hughes数据未碰。
- 还账第2条未还：CI绿才切换，pin→备份→真切换→
  工作台真同步，估计2026-12-31至2027-01-02（估计）。
