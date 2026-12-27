# TRASH-CHECK 20261226

回收站残留面形状判定唯一权威 `src/common/trash_value.py`（委托
upgrade_value 旗标/文本）；restore-check-b 的回收站记录读面清洗
不重做，本批查写/恢复/清空与账号回收站。

- 文件回收站恢复：`stored_name` 只认单层普通名，空名/`.`/`..`
  绝不把条目目录/回收站根当备份移走（探针实证 `..` 会 copytree
  整个回收站并尝试 rmtree），`backup.json` 是记录本身不恢复，
  带分隔符不 basename 折叠；条目目录是符号链接时拒绝恢复
  （绝不移走回收站外文件），列表/清空/审批幂等跳过符号链接
  条目（单条 purge 摘链接口径不变）。
- 彻底删除确认只有真 `True`：`confirm="false"` 直构/None/容器
  一律 400 不删。`backup_id` 以条目目录名为准，记录内伪造 id
  不回显；空/垃圾 `approval_id` 不命中空审批记录。记录文件
  64KiB 封顶、深嵌套不崩，`deleted_at` 封顶。
- 可见性 area 白名单：Space 只认 shared/private、旧区只认
  legacy/public（空读 legacy），垃圾 area fail-closed 不可见，
  viewer 绝不因 area 垃圾绕过只读门彻底删除；非 dict 记录不崩。
- 执行删除：审批 inputs 容器 path/account/kind 不 repr 骑行；
  条目目录新建不共用撞名/预置链接；文件名为 `backup.json` 时
  换存名 `backup.json.trash` 保内容不被记录覆盖；记录写失败
  把文件移回原地诚实 500，不报假 deleted。
- 账号回收站（a3m）：登记表/条目清洗后读，非 dict 不崩、容器
  字段不骑行、身份以登记键为准；只有 `in_trash` 且真到期才
  真删，已恢复/垃圾状态绝不真删，naive `purge_after` 按 UTC
  不崩整批，垃圾时钟整批不删；登记容器 principal/reason 拒绝；
  真删时本地记录各节形状守卫。

未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
存量坏行只跳过不回写（删数据待 Hughes 批）。
