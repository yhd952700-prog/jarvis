# VAULT-CHECK-F 20261227
残留面续批（vault a/b/c/c2/d/e、transit、secret、credential、plugin-f vault_ref 已判定未重做），探针只临时目录实证、守卫先红5后绿5。判定仍归唯一权威 src/common/vault_value.py（secret 形委托 session_value.secret_shaped_text，Windows 别名委托 path_value.alias_component_or_none）。
1. 隐形影子身份/secret 骑行：CGJ/变体选择符 id、secret 形 id/actor/posture、purpose secret+bidi 原样进审计/报表。现 _invisible 拒 Cc/Cf/Cs/Zl/Zp/CGJ/VS/tag（ZWNJ/ZWJ 保留），id/actor/posture secret 形拒绝且 NFC 折叠，purpose secret 形整段读空、隐形剥离；actor 垃圾 fallback 读 bot:unknown 不回吐容器。
2. 垃圾 cap/fallback 崩与扩宽：vault_text/id/transit_text cap="x" 裸崩、天文 cap 扩宽、backend/code 容器 fallback 裸崩、priority 巨 int 崩/1e308 照收、巨填充 strip 整段扫描。现 cap exact 有界判定（text≤131072、transit≤4M 合法密文面保留）、fallback exact 判定、priority 有界正数、原始长度先判。
3. 地址/段形状：vault_addr 垃圾端口 :99999/:0、secret query、bidi fragment 照收、坏 IPv6 裸崩；vault_segment CON/con.txt/key. 保留名尾点别名照收。现端口/query/fragment/secret/空白判定、urlparse 异常读空，段委托 path 别名唯一判定。
4. dict 别名/无界：vault_dict deepcopy evil 钩子、共享 DAG、NaN/孤 surrogate 照存；transit_data/rows 返回别名可回填篡改。现 plain 有界深拷贝（深16/节点10000/字符1M，凭证 secret 值合法保留），transit/rows 零别名，垃圾行跳过。
5. 重复/无界扫描：needles 重复/surrogate/64×100k 总长、claim 整表拷贝、finalize 规范化重复 states 后者覆盖。现 needles 去重封总长200k、claim/finalize/keys islice 有界、states 首行胜。
验证：守卫5绿；回归 vault a–f 40 passed，plugin-f/path-b/secret-c/log-redaction 18 passed（--noconftest 高载标注，CI终态为准）；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes已批删，须备份+清单+CI绿轮，本线未删）；真 Vault 集群/真账号/Windows/CI终态/常驻旧树未验。
