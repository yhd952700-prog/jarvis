# ROTATION-CHECK 20261226
唯一权威 src/common/rotation_value.py。
缺陷：未知 key_type 静默 JWT 策略；NaN/未来 created_at 读未到期；now=0 被墙钟替换；字符串/bool/负 TTL 垃圾计算；auto_rotate=False 被忽略真轮换；垃圾 key 行崩 check 面、expires 垃圾骑行；垃圾 rotate 结果/参数照收；DEFAULT_POLICIES 别名可变全局；单例忽略后绑 manager；history 无界。
修复：Policy 形状判定、check/schedule fail-closed（未来到期）、行清洗、rotate 结果判定、策略拷贝、单例后绑、history 封顶 1000。
验证：守卫先红6后绿，回归 sec05/06 合计46 passed（--noconftest 高载，终态 CI）。
残留：存量坏行不回写；真账号/常驻旧树未验。
