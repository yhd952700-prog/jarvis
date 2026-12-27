# LOCK-CHECK 2026-12-26 锁文件核查

基线 integration `bf2df0c9c`。范围：git 跟踪的锁文件共 5 份
（`uv.lock` + 4 份 `package-lock.json`），可解析、与同目录 manifest
的 name/version/dependencies/devDependencies/workspaces 一致、registry
条目带 version+integrity；外部注册表只登记不探活。

## 结果

- `uv.lock`：476 包无重名，根包 `jarvis-ai-os 2.0.2` editable 与
  pyproject 一致，根依赖名集合与 pyproject dependencies 全等，全部
  optional-dependencies extras 均在锁内，registry 包全有 sdist/wheels。
- `frontend/package-lock.json`（380 条目）、
  `sdk/javascript/jarvis-sdk/package-lock.json`（421 条目）、
  `src/integrations/activepieces/runtime/package-lock.json`（2 条目）：
  lockfileVersion 3，name/version 与 package.json 一致，根依赖同步，
  registry 条目 integrity 全齐。
- 真缺陷 1，已修：`src/integrations/openclaw/ts_runtime/package-lock.json`
  漂移——package.json 已加 `vendor/openclaw/ai` workspace 与
  devDependencies `vitest 5.0.5` / `ws 8.23.0`，锁仍是旧三 workspace、
  无 devDependencies，`npm ci` 在本机 npm 10.9.4 上直接
  `Cannot read properties of null (reading 'edgesOut')`。用 npm 11.21.3
  `npm install --package-lock-only --ignore-scripts` 重生（72 条目，
  四 workspace + devDependencies 齐全），package.json 未动。
  SBOM-ts-runtime 早已登记 vitest/ws，license_inventory --check rc0。
- 分类非缺陷（无锁面）：sidecar 零第三方依赖不需锁；go-engine 与
  Go SDK 零 require 不需 go.sum；eap click-through 的
  package-lock.json 由其自身 .gitignore 忽略；Rust SDK 为库，
  Cargo.lock 被根 .gitignore 的 `*.lock` 通配忽略（`!uv.lock` 例外
  只保 uv 锁），符合库不提交锁的惯例。

## 守卫

`tests/test_lock_check_20261226.py` 先红 1（ts_runtime devDependencies
漂移）后绿：全部跟踪锁可解析且与 manifest 同步、uv.lock 根包与
pyproject 对齐、无锁面确为零依赖。`--noconftest` 主机高载如实标注，
终态以 CI 为准。

如实未验：外部注册表存活、npm ci 全量安装、CI 终态、全量 conftest。

## 续批 b：锁机制残留形状（2026-12-26）
判定归新唯一权威 `src/common/lock_value.py`（敏感键剥离委托 memory_value）。
1. InstanceLock name/subdir 路径穿越（`../../evil` 逃 run 目录）、容器 name repr 成文件名、容器 root 崩。现单段/相对子目录/根判定 ValueError。
2. publish 敏感键/NaN/容器 pid 照写 holder JSON；read_holder 非 dict 原样出、describe 容器 repr/换行伪造。现清洗+严格 JSON、非 dict 读 {}、描述判定。
3. is_pid_alive bool/float 强转、巨 pid OverflowError 崩。现只认有界整数/数字串，垃圾 None。
4. 桌面 acquire 容器 task/actor str() repr 落盘。现单行判定拒绝。
5. DistributedLock 裸串 node_addrs 逐字拆、NaN/负/bool 超时、容器 key/backend/directory 崩。现构造判定、垃圾 key/超时 fail-closed 回 False。
6. exclusive_file_lock NaN/inf/字符串超时（inf 挂死）；idle _parse_timeout("inf") OverflowError 崩。现判定拒绝/回落。
守卫 tests/test_lock_check_b_20261226.py 先红 6 后绿 6（--noconftest 高载，CI 终态为准）；atomic+instance 回归 5 passed，idle 子集 4 passed（2 error 稀疏树缺 sidecar 既有）；desktop s3_4 5 红同为稀疏树缺 sidecar。

## 续批 c：离席锁残留形状（2026-12-27）
范围：lock-check-b（锁文件/InstanceLock/桌面 acquire/DistributedLock/
exclusive_file_lock）、mutex/lease/semaphore 已覆盖面未重做；本批查
离席锁（idle_lock）+ 账号锁设置 + tus 键控锁残留面，探针先实证。
判定扩唯一权威 `src/common/lock_value.py`
（finite_time/idle_timeout_int/idle_timeout_env，主体委托 principal_names）。
1. 容器/空主体 str() 化成锁记录键（`['alice']` 真锁、空串真锁）。
   现 principal_or_none 判定，垃圾不锁不记活动。
2. 容器/换行/超长 reason 原样落盘回吐。现单行 64 字判定，垃圾读 manual。
3. NaN/inf/容器活动时间：NaN/inf 静默关闲置锁、容器 float() 崩认证面；
   lock_state 垃圾 now 崩/NaN 状态；check_locked inf/容器 iat 同类。
   现 finite_time 判定，垃圾不记/回落墙钟。
4. 存量显式锁垃圾行：容器/"false"/bool locked_at 崩 lock_state 或读
   1970 锁，extra/secret 字段随下次落盘骑行。现逐行判定清洗，
   只留 locked_at/reason/principal。
5. env 超时浮点串 "0.9" 截断成 0 静默关锁、负数夹取；set 超时
   float/str 截断照收。现整数文本/真 int 判定，垃圾回落/ValueError。
6. account_settings："false" 串读 True、[] 读 False、bool/float
   超时读 1/60。现只认真 bool/真 int，垃圾回落默认/拒绝。
7. tus 键控锁容器 id unhashable 崩、锁表按 id 无界累积。现 id
   形状判定、512 上限淘汰未持有锁（持有中永不淘汰）。
守卫 tests/test_lock_check_c_20261227.py 先红 10 后绿 10
（--noconftest 高载，CI 终态为准）。
残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。

## 续批 d：锁残留形状（2026-12-27）
范围：lock a/b/c、mutex/lease/semaphore、atomic 已覆盖面未重做；
本批查 InstanceLock 符号链接/holder 读面、lock_value evil 子类、
桌面锁篡改 depth、DistributedLock 构造/状态视图，探针只临时目录。
判定扩唯一权威 `src/common/lock_value.py`（精确类型、有界 holder）。
1. evil str/dict 子类钩子崩 lock 判定且 secret 外抛；holder 嵌套
   secret 变体/十万字 pad 骑行。现精确类型、secret 键归一剥离、
   字符串/键数/深度/总预算有界（token_count 等普通键保活）。
2. InstanceLock 跟随预埋 lock 文件符号链接锁住/写链接目标；
   publish 可预测 tmp 符号链接覆盖任意可写文件。现 lock/dir
   符号链接拒绝 + O_NOFOLLOW，publish 随机名 O_EXCL 原子写。
3. holder 元数据无界读、重复键后者胜、NaN 常量照收、meta
   符号链接跟随。现 64KiB 有界、重复键/非有限常量整份拒绝、
   meta 链接读空。
4. 桌面锁篡改 _depth 字符串 acquire 崩、篡改后 release 搁浅
   OS 锁；InstanceLock 篡改 _fd 字符串读 held。现 depth/fd
   精确判定，垃圾不崩不搁浅。
5. DistributedLock retry_count/节点表无界照收；篡改 lease 视图
   status 崩且 holder secret 骑行。现构造封顶、视图逐字段判定。
守卫 tests/test_lock_check_d_20261227.py 先红 6 后绿 6；
回归 lock b/c/d+mutex+single-instance+atomic 39 passed
（--noconftest 高载标注，终态以 CI 为准）。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
