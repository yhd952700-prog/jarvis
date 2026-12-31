# MARKET-CHECK 20261227
范围：技能分享包（市场替代面）skill_share build/verify/load_signer/is_share；feed market-intel 已判定面未重做。探针只临时目录先实证。
判定唯一权威 src/common/market_value.py，exact 类型钩子不跑。
真缺陷：容器 skill_id/name/space/exported 签名骑行+zip 条目名 secret；evil 子类崩外抛；files str 值/容器键崩、盘符/换行路径照收；max_total inf/NaN 绕 zip-bomb 上限、str 崩；trusted 裸串逐字拆、容器项 str()；signer 非 dict 崩；清单重复键后者胜、额外 secret 键骑行回吐；blob str 崩；签名者路径容器/目录崩、符号链接跟随、无界读；权限声明 list() 裸串拆字。
修复：全判定 fail-closed，清单严格解析（重复键/NaN 拒、1MiB 有界），回吐白名单重建，公钥32/签名64 长度，条目封顶，签名者路径判定+链接拒+有界读。
验证：守卫红4绿5；窄回归守卫+share+manifest 19 passed/3 红 stash 同红（稀疏缺 ui2，--noconftest 高载标注）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
