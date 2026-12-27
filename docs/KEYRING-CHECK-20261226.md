# KEYRING-CHECK 20261226
OS 钥匙串残留面（vault-check-c 第7项已覆盖 priority NaN/后端名/storage_dir 容器/KEK 字符串/条目非文本，未重做），探针先实证、守卫先红5后绿5。判定扩唯一权威 src/common/vault_value.py（vault_kek_entry），os_keyring 单出口不变。
1. 路径形状崩面：bytes/int/爆炸 __fspath__、NUL、代理字符 storage_dir 原崩 load/store/delete。现 _username 判定读空，合法 PathLike 照常，绝不 repr 成身份。
2. 后端假可用/属性爆炸：priority/name 属性爆炸原崩状态面与读面；无方法/不可调用方法的后端原报 available。现 _backend 形状判定（priority+三方法可调用+fail/null），名爆炸回落类名。
3. 删除假成功：静默 no-op 后端 delete 原报 True 条目仍在；不存在亦报 True（与文档不符）。现删前查在位、删后验证消失，损坏条目可删。
4. store 覆盖既有条目：load 瞬时失败（锁定）后 store 原覆盖有效 KEK，旧 master 永久解不开。现既有条目拒覆盖（同值幂等、异值/损坏先删再写、读失败拒绝）。
5. 条目非规范形：内部空白/缺 padding/非规范尾/巨值条目原宽松解码。现只认规范 base64 44 字符 32 字节（外围空白容忍），巨值先封顶。
环境口径不变：JARVIS_OS_KEYRING 只有显式 0/off/false/no/disabled 跳过（部署门登记，钥匙串是严格分支，垃圾值照走钥匙串不回落弱文件）。
残留：存量坏条目不回写（删数据待 Hughes 批）；真 OS 钥匙串（Win/macOS/Linux 桌面会话）/CI 终态未验；状态面 available 是后端发现口径，不探活锁定状态（探活会弹解锁窗）。
