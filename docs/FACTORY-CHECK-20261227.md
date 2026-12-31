# FACTORY-CHECK 20261227 工厂核查

provider 工厂（provider-check-e）、集成 adapter 工厂、电脑后端
工厂已判定面未重做。本批残留：内核工厂、插件工厂、升级源
工厂、存储工厂。探针只临时目录先实证，判定唯一权威
`src/common/factory_value.py`（scope 词表委托 executor_value）。

真缺陷与修复：
1. 上下文工厂 scope L99/容器 secret 照收骑行 bundle、
   mechanism 垃圾串照收后 compress 崩 `.value`。现构造判定
   （exact 枚举或 exact token、L0-L7），垃圾中性 ValueError；
   set_scope 容器/evil 钩子崩且 secret 外抛，现同判定零回吐；
   篡改 mechanism/scope 在 compress 拒绝不崩不骑行。
2. add_input/compress 垃圾行裸崩、裸串逐字迭代、
   correlation_id 容器 secret 骑行。现 exact ContextInput +
   exact 类型判定，correlation 只认有界单行文本，垃圾丢弃。
3. 执行工厂 scope 垃圾未先判定就建子引擎。现构造先判定
   L0-L7，垃圾中性拒绝。
4. **插件工厂恒崩**：`src/plugins/base.create_plugin` 调不
   存在的 `PluginManager.create_plugin`，每次 AttributeError。
   无插件类型注册表可构造，现形状判定后诚实 PluginLoadError
   （按名加载走 manager.create_plugin），不假成功不裸崩。
5. 升级源工厂 timeout 垃圾/负数/bool 照存、sha 容器崩
   `.strip()`、容器路径裸 TypeError。现 timeout exact 有限
   (0,300]、sha exact hex64、路径 exact str/Path 有界，
   垃圾 ManifestError 零回吐；空串仍读未配置。
6. 存储工厂 evil str type 钩子崩 secret 外抛、unknown kwarg
   静默忽略（path 拼错静默用默认路径）。现 exact token 判定，
   unknown option 中性拒绝。

验证：守卫先红 6 后绿 6；窄回归守卫+context 两套+storage+
upgrade-source+plugin 两批 57 passed/2 skipped/3 红
（--noconftest 高载标注）：upgrade http 1 红 stash 基线同红
（venv 缺 go-engine），plugin 2 红为 AUDIT_DB_PATH 未设环境，
设后与守卫同跑 8 passed。ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号/真插件加载。
