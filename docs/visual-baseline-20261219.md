# JARVIS 工作台视觉基线清单 2026-12-19

依据：Hughes 2026-12-19 10:23 PST《工作台永久保护》总指令（摘要 ~/workspace/jarvis-2.0-programme/WORKBENCH-PROTECTION-20261219.md）。底层可全面升级，工作台外观锁定；本清单是替换前后的对照基准。

## 1. 基线锚点

- 基线 commit：`2101c2117dc012264f1a6be9651f9f260140054d`（integration/jarvis-2.0，dual converge 合 fe4 590cb665 后 ff）
- 受保护 tag：`workbench-visual-baseline-20261219`（annotated，指向上述 commit；tag message 内含形态定版全文）
- 基线分支：`visual-baseline/20261219`（自基线 commit 分出，本清单与 diff 工具在此分支提交）
- 前端唯一权威 = ui2（FRONTEND-CANON.md §0，2026-12-19）：作者源 `ui2-clean/index.html` + React islands 源 `frontend/src/workbench/`（构建注入，禁手改 bundle）；`ui2-workbench/` 为 `ui2-clean/sync-workbench.py` 同步生成副本（md5 断言）。`console/` + `console-src/` 为旧驾驶舱回滚面，退役登记在案，不在本基线保护范围。
- 截图基线与基线 commit 的前端等价性已实测：`git diff 590cb665 2101c211 -- ui2-clean ui2-workbench frontend design assets` 为空（逐字节一致），且 590cb665 是 2101c211 的祖先。故 §6 截图即基线 commit 的真实形态。

## 2. 形态定版（最新裁定为准，不回退旧四入口）

| # | 定版项 | 内容 | 证据面（截图 §6 / 源码） |
|---|---|---|---|
| 1 | 菜单四项 | 工作 / 组织架构 / 连接模型 / 设置（无「聊天」项，点员工即聊天） | desktop1440-05-menu / mobile390-05-menu |
| 2 | 用量只在设置 | 用量仅在 设置-用量 组，无独立用量入口，切回其他页无泄漏 | *-14-settings-usage；verify 脚本断言 |
| 3 | 左栏一行 | 员工行桌面 64px / 手机 60px，名+职一行、预览第二行，左栏可折叠 | *-03-after-create-chat / *-22-reload-oldstate |
| 4 | 底部入口 | 连接应用 / 工具 / 技能（桌面底栏；手机底左宫格、底中吉祥物、底右铃） | *-16-apps / *-17-skills / *-18-tools |
| 5 | 桌面三区 | 左员工（可折叠）/ 中聊天工作 / 右真实电脑（电脑+操作台） | desktop1440-03 / -15-work |
| 6 | Living 二级 | Living 舞台为 Space 二级页面（公司舞台 actor + 派活/空间消息） | *-08-company-stage / *-09-stage-task / *-10-stage-msg / *-11-space-page |
| 7 | 手机 Companion | 独立布局同后端：左上设置、右上橙色＋、底左宫格、底中吉祥物、底右铃；点员工进全屏聊天，不切桌面模式 | mobile390 全套 27 张 |
| 8 | 14 吉祥物 | 吉祥物家族 jarvis-family-01..14，7x2 对称网格选择；Jarvis 本体 jarvis-family-00 固定不可选（后端 422）；ID/名称/特征见 §5 | *-02-create-form；ui2-clean AVATARS + rig/assets/rig-00..14 |
| 9 | 无账号墙 | 无账号/无注册/无登录墙，开机直达控制台；空 Bot 列表，用户自建，无系统自带 Bot；连模型一屏可跳过 | *-01-empty / *-19-models |
| 10 | 设置五组 | 通用 / Bot / 权限 / 保险库 / 用量，精华一屏一组 | *-12 / *-13 / *-14-settings-* 四张 / *-24-settings-bot-reminder |
| 11 | 连接应用形态 | 96 应用 / 12 类，类内 6 预览 + 查看全部，两列行；未连诚实标注 | *-16-apps |
| 12 | 组织架构 | JARVIS 总负责人 → Space 主管 → 成员，org 节点 + 状态徽章，真实 Agent 数据渲染 | *-06-org / *-07-create-space |

形态冲突调和：旧指令文内四入口（聊天/组织架构/用量预算/连接模型、左上菜单）与 Hughes 最新裁定冲突时以最新为准，保护的是上表形态，绝不回退旧形态。

## 3. 前端源文件清单 + md5（基线 commit 实测）

### ui2-clean/（10 文件）— 作者源（index.html 为唯一手写源，foundation/hermes inline 为注入件）

| 文件 | 字节 | md5 |
|---|---:|---|
| `ui2-clean/PATCH-REGISTER.md` | 3462 | `3bac138c916d4a78a106e9707debda7e` |
| `ui2-clean/README.md` | 2546 | `7db9c2f980bd5be31944dcb42ed9d529` |
| `ui2-clean/build-candidate.py` | 2417 | `ad6f0c7c0766311fb0953d70d59b283b` |
| `ui2-clean/foundation.inline.js` | 40653 | `b65798936fb6d35d797528a2e22f288b` |
| `ui2-clean/hermes.inline.js` | 11925 | `3880c6badfaf09b4f720d7e978f82e38` |
| `ui2-clean/index.html` | 1205317 | `7bcfc0282c2dfc7e4fc0d6cb2e0e4f20` |
| `ui2-clean/manifest.webmanifest` | 629 | `d80173d96ac0750c67705413fae08971` |
| `ui2-clean/sync-workbench.py` | 3626 | `9b1fa6819210eefc94dc1aae6cdbaea1` |
| `ui2-clean/icons/icon-192.png` | 33247 | `f2576493007ce24ce5c9909970fcd151` |
| `ui2-clean/icons/icon-512.png` | 142617 | `f5f07a6734ac5080848c680221e9fc73` |

### frontend/（28 文件）— React islands 源（构建注入 ui2，禁手改 bundle）

| 文件 | 字节 | md5 |
|---|---:|---|
| `frontend/README.md` | 1630 | `9ef609811361f09f3d8fe7046bac3235` |
| `frontend/package-lock.json` | 58750 | `df4c4b8278266c0bde20ca0b7984abb8` |
| `frontend/package.json` | 604 | `e2cd3469e6c949634a3efc0b5b9ef927` |
| `frontend/tsconfig.json` | 817 | `7cbdb9cc5680fd28de675ef6bf8658a6` |
| `frontend/vite.islands.config.ts` | 684 | `70c7d8be0b1af79713cccf1a7d37ae62` |
| `frontend/scripts/inject-islands.mjs` | 982 | `28ed7a06daf36e7c8f13772fa1eeecfb` |
| `frontend/src/workbench/apps-island.tsx` | 19127 | `288775b950ebb497e3657322879c7cd3` |
| `frontend/src/workbench/cards-island.tsx` | 19754 | `2cfb3852828cfb8d53eaa201a1dc7aca` |
| `frontend/src/workbench/computer-island.tsx` | 14154 | `a4dfc406379e1a58d4d84a139693e939` |
| `frontend/src/workbench/connect-island.tsx` | 19363 | `882b2823b91d0df6de3065268705da92` |
| `frontend/src/workbench/create-island.tsx` | 3286 | `fcfba9ae0ec4eb9b17c01e151f4f501d` |
| `frontend/src/workbench/entry.ts` | 1714 | `189fde1df7e7489da62948a60ec995ba` |
| `frontend/src/workbench/files-island.tsx` | 8347 | `2a72b957ce48a00da06f58ee4f0ba4b8` |
| `frontend/src/workbench/islands.tsx` | 10382 | `a91c15159b277f2dde51e51714ac7bcd` |
| `frontend/src/workbench/live-updates.ts` | 11794 | `ad636c975e3db1df2575fae9c8c606af` |
| `frontend/src/workbench/markdown-stream-blocks.ts` | 11752 | `5f9243c3adefbcd4741b98f704a9b995` |
| `frontend/src/workbench/mobile-island.tsx` | 6850 | `f220173c0d45b3742bf0fa1ee5018a11` |
| `frontend/src/workbench/model-usage-island.tsx` | 13492 | `06d7b91b65a45df43d74214d9f78b3c7` |
| `frontend/src/workbench/notify-island.tsx` | 6925 | `c6fdcd2e542b5b7830ca7195df67d502` |
| `frontend/src/workbench/org-stage-island.tsx` | 23399 | `d363675d16ab4641d28e80b3121e7eee` |
| `frontend/src/workbench/profile-island.tsx` | 37546 | `3e4e5a5892489bf749668596caa67b78` |
| `frontend/src/workbench/room-island.tsx` | 8427 | `524d13633d1a234e3f24514d35f92c88` |
| `frontend/src/workbench/session-island.tsx` | 9694 | `2be02a21f05cd984f9a2ec304bf2f21c` |
| `frontend/src/workbench/settings-island.tsx` | 53138 | `0135931ee10930746fe3fec9032cd894` |
| `frontend/src/workbench/skills-island.tsx` | 25980 | `3eed19f9bedf52d638770f911c9f5d1d` |
| `frontend/src/workbench/task-island.tsx` | 6821 | `825667dc58f189a6b81427e5cb0f6a17` |
| `frontend/src/workbench/terminal-island.tsx` | 8369 | `6991825beea9d78af0023f9ebb7c0d49` |
| `frontend/src/workbench/transcript-follow.ts` | 8135 | `853b4e85be268778829001623b997c3c` |

### ui2-workbench/（99 文件）— 同步生成副本（含 rig 吉祥物分层资产 rig-00..14）

| 文件 | 字节 | md5 |
|---|---:|---|
| `ui2-workbench/build-single-file.py` | 4681 | `b342c52d620f81dd3e8056cc8ca0304f` |
| `ui2-workbench/index.html` | 1205317 | `7bcfc0282c2dfc7e4fc0d6cb2e0e4f20` |
| `ui2-workbench/manifest.webmanifest` | 629 | `d80173d96ac0750c67705413fae08971` |
| `ui2-workbench/sw.js` | 5566 | `548bdaf247214654a03df7e4618592fe` |
| `ui2-workbench/icons/icon-192.png` | 33247 | `f2576493007ce24ce5c9909970fcd151` |
| `ui2-workbench/icons/icon-512.png` | 142617 | `f5f07a6734ac5080848c680221e9fc73` |
| `ui2-workbench/rig/README.md` | 3028 | `5c15862a1ae1f46719be2d468a0ed935` |
| `ui2-workbench/rig/rig-engine.js` | 26867 | `7c8be569d314a5c6b7ae9f3d21dd9c76` |
| `ui2-workbench/rig/segment.py` | 17311 | `8e7ac2a7916ac4d7bf57f28f54654ccd` |
| `ui2-workbench/rig/assets/rig-00/accessory.png` | 1096 | `9529cf30d5179f536bcf065741b10b6f` |
| `ui2-workbench/rig/assets/rig-00/base.png` | 148307 | `2d020ae37ac687fc6aa52710fbf715a6` |
| `ui2-workbench/rig/assets/rig-00/eyeL.png` | 12996 | `9cf24155dea8d31d69eaec08e4216fe4` |
| `ui2-workbench/rig/assets/rig-00/eyeR.png` | 11061 | `7bd4d496ca9baf41709f2edcee14b440` |
| `ui2-workbench/rig/assets/rig-00/mouth.png` | 5312 | `ea573671b8bbf52236ac305b785cef6f` |
| `ui2-workbench/rig/assets/rig-00/rig.json` | 1082 | `78a430d485a73ba36064aab6ae9a1279` |
| `ui2-workbench/rig/assets/rig-01/accessory.png` | 93567 | `03c892902cbec742703c243ec3610a16` |
| `ui2-workbench/rig/assets/rig-01/base.png` | 168764 | `f5786415f208b49164b9dc1d261e5e52` |
| `ui2-workbench/rig/assets/rig-01/eyeL.png` | 13899 | `b2cccd82115e4955642cbabfb2582543` |
| `ui2-workbench/rig/assets/rig-01/eyeR.png` | 13910 | `371523c77759cc21a6fa2c838527b970` |
| `ui2-workbench/rig/assets/rig-01/mouth.png` | 8026 | `54e3c38b536de648ad2dedfaa13b3a66` |
| `ui2-workbench/rig/assets/rig-01/rig.json` | 1110 | `ad4085d568732c4a1772f76720fe93c8` |
| `ui2-workbench/rig/assets/rig-02/accessory.png` | 60562 | `a07b1143e1110a9eb83b3d096785ec83` |
| `ui2-workbench/rig/assets/rig-02/base.png` | 144593 | `dddf27245001add76524ed61fe66f814` |
| `ui2-workbench/rig/assets/rig-02/eyeL.png` | 14061 | `80a89a645f511b34b4f180d24fd6d46f` |
| `ui2-workbench/rig/assets/rig-02/eyeR.png` | 12621 | `7b88cf36845e7705eb2684b77cb74ade` |
| `ui2-workbench/rig/assets/rig-02/mouth.png` | 6368 | `3de5c85cf88a5605f455dec5c0bc36ab` |
| `ui2-workbench/rig/assets/rig-02/rig.json` | 1095 | `cdab29e33dd4df652c0c6c07e5de6a27` |
| `ui2-workbench/rig/assets/rig-03/accessory.png` | 25455 | `f25b24938d391a7b6f60197893e923d7` |
| `ui2-workbench/rig/assets/rig-03/base.png` | 143973 | `a8e88da22035649b1ef1ff4a232f804d` |
| `ui2-workbench/rig/assets/rig-03/eyeL.png` | 15769 | `2b779aa1f230fda5b7d3007ddf5c8189` |
| `ui2-workbench/rig/assets/rig-03/eyeR.png` | 14874 | `2fc50c3d1ce7904e775260fd71df2933` |
| `ui2-workbench/rig/assets/rig-03/mouth.png` | 8039 | `85d3b6b7396b0bf7c2d68e143f0880c5` |
| `ui2-workbench/rig/assets/rig-03/rig.json` | 1090 | `8f9bbb9721cf082ec9f01dfc0c859718` |
| `ui2-workbench/rig/assets/rig-04/accessory.png` | 56776 | `e2b757c4167cd6cd1b0939e48dcd284c` |
| `ui2-workbench/rig/assets/rig-04/base.png` | 143934 | `26196fa7b4ca8dc2c59422a54638445d` |
| `ui2-workbench/rig/assets/rig-04/eyeL.png` | 14894 | `fd14c3b49e5411878e2bc5d8116d8d79` |
| `ui2-workbench/rig/assets/rig-04/eyeR.png` | 13167 | `e9868420f9d1fce7b293c355ca90da50` |
| `ui2-workbench/rig/assets/rig-04/mouth.png` | 6326 | `cc3e087364c0531b9f3526a5512e84b9` |
| `ui2-workbench/rig/assets/rig-04/rig.json` | 1092 | `6c8ebade8926def35af50a2158607c9f` |
| `ui2-workbench/rig/assets/rig-05/accessory.png` | 59327 | `497f347ff3d79ff20be47b2e2e7f7ffc` |
| `ui2-workbench/rig/assets/rig-05/base.png` | 161880 | `3cc13fce58da8e710651c3d950995553` |
| `ui2-workbench/rig/assets/rig-05/eyeL.png` | 14077 | `0fba4b0fa25cd6bcc79813b10e129992` |
| `ui2-workbench/rig/assets/rig-05/eyeR.png` | 12403 | `79c4539a159f1d7e7efe732c034f58c9` |
| `ui2-workbench/rig/assets/rig-05/mouth.png` | 6254 | `7062589b3caea8b414930e51bb2972aa` |
| `ui2-workbench/rig/assets/rig-05/rig.json` | 1092 | `4779d17a68eb06af700df6a2bcef8dd4` |
| `ui2-workbench/rig/assets/rig-06/accessory.png` | 44999 | `d948f96f11d7610ee32fe6a219185a9c` |
| `ui2-workbench/rig/assets/rig-06/base.png` | 156482 | `04861321b567647966d03de61643803d` |
| `ui2-workbench/rig/assets/rig-06/eyeL.png` | 13756 | `3501c00355f14f9dd6df367213b9cb5c` |
| `ui2-workbench/rig/assets/rig-06/eyeR.png` | 12227 | `d820b19c0d0f3c9284a8cfd34c662b95` |
| `ui2-workbench/rig/assets/rig-06/mouth.png` | 6345 | `55c32679a59f9e27ee32da30d726b29b` |
| `ui2-workbench/rig/assets/rig-06/rig.json` | 1108 | `8d3d50fa9d5275d2c9f9c24615e6fda1` |
| `ui2-workbench/rig/assets/rig-07/accessory.png` | 21648 | `e93cea5ec0211efde12236b95a216e5a` |
| `ui2-workbench/rig/assets/rig-07/base.png` | 152996 | `188c76488dd1554147349cd3dcd9441e` |
| `ui2-workbench/rig/assets/rig-07/eyeL.png` | 13444 | `becd99c695c4bf3dc8cf69cebdf9fb7a` |
| `ui2-workbench/rig/assets/rig-07/eyeR.png` | 12645 | `0803999a0114f6419917d29af55e3af6` |
| `ui2-workbench/rig/assets/rig-07/mouth.png` | 6098 | `5def52498f704624a61d6ad3c08c652a` |
| `ui2-workbench/rig/assets/rig-07/rig.json` | 1105 | `38c5c653bfbe7a76e9ef3228c8ac35fc` |
| `ui2-workbench/rig/assets/rig-08/accessory.png` | 86281 | `1562144e0b3f924117d806a1271dbaab` |
| `ui2-workbench/rig/assets/rig-08/base.png` | 145493 | `b975000b83e9c04994e8025735e46876` |
| `ui2-workbench/rig/assets/rig-08/eyeL.png` | 15552 | `fb1a466f42b628870e136665a9a7d00f` |
| `ui2-workbench/rig/assets/rig-08/eyeR.png` | 14415 | `23e111887c4acbc1615d6dc6cc3cb722` |
| `ui2-workbench/rig/assets/rig-08/mouth.png` | 6133 | `51278a68846955fecbb4e08d38a92c1c` |
| `ui2-workbench/rig/assets/rig-08/rig.json` | 1099 | `2edca3c9f26a67f1134f77d41278ef1a` |
| `ui2-workbench/rig/assets/rig-09/accessory.png` | 70320 | `3df1c9af6cf1f793575fab1db9348c21` |
| `ui2-workbench/rig/assets/rig-09/base.png` | 152390 | `2ac6c532b6b3d8d4707910e17b2c8455` |
| `ui2-workbench/rig/assets/rig-09/eyeL.png` | 13786 | `64c7b47937ccf2e3a550348b04cf768f` |
| `ui2-workbench/rig/assets/rig-09/eyeR.png` | 12769 | `50a49dcb45cf9d8038533a330ebb1b07` |
| `ui2-workbench/rig/assets/rig-09/mouth.png` | 7530 | `0da2e3c7c61ecd8f228769a3581415f7` |
| `ui2-workbench/rig/assets/rig-09/rig.json` | 1116 | `56396c3ada0c4a4b724d138b5b52ab81` |
| `ui2-workbench/rig/assets/rig-10/accessory.png` | 39106 | `cd65bd21499b8da1a4de4e05dec06464` |
| `ui2-workbench/rig/assets/rig-10/base.png` | 156561 | `d83a587e163b839122e3a34f17978e0c` |
| `ui2-workbench/rig/assets/rig-10/eyeL.png` | 15411 | `092bef897757d8a2a8d5f81f404474a8` |
| `ui2-workbench/rig/assets/rig-10/eyeR.png` | 14045 | `986e1b8c72e528a09b40d8993c144744` |
| `ui2-workbench/rig/assets/rig-10/mouth.png` | 6287 | `c1f8fd28d717fdc6825469d15aa04471` |
| `ui2-workbench/rig/assets/rig-10/rig.json` | 1104 | `6f5da2f15e52b60b83d754f827750c4e` |
| `ui2-workbench/rig/assets/rig-11/accessory.png` | 1096 | `9529cf30d5179f536bcf065741b10b6f` |
| `ui2-workbench/rig/assets/rig-11/base.png` | 151405 | `de60c407878fe49c3dfe06fe948f28ff` |
| `ui2-workbench/rig/assets/rig-11/eyeL.png` | 14257 | `0a0dc1f53bcc7f6f1e24a5e60cd530f0` |
| `ui2-workbench/rig/assets/rig-11/eyeR.png` | 13530 | `6bbeac1093dd6fd26f701cca1e3cf5ba` |
| `ui2-workbench/rig/assets/rig-11/mouth.png` | 6410 | `c7b880a486f1e9f1328cb24e17f364cd` |
| `ui2-workbench/rig/assets/rig-11/rig.json` | 1078 | `28a7f9295c32fef646ce58c2c9b4eaf9` |
| `ui2-workbench/rig/assets/rig-12/accessory.png` | 58259 | `0f1d42b6d3a480309b678bf71d7ddf4d` |
| `ui2-workbench/rig/assets/rig-12/base.png` | 155047 | `398a8d76d396fe53f0655d64e1d60152` |
| `ui2-workbench/rig/assets/rig-12/eyeL.png` | 14424 | `b5b49359601ab73c96c01b1c66543b96` |
| `ui2-workbench/rig/assets/rig-12/eyeR.png` | 12810 | `e79f62b8e9b96a34f826f701b2ff1b49` |
| `ui2-workbench/rig/assets/rig-12/mouth.png` | 6063 | `9cc87551d6e06ab67a646e1f8dda6bee` |
| `ui2-workbench/rig/assets/rig-12/rig.json` | 1103 | `fdeadcba01d9e3db77c15d0f649073a4` |
| `ui2-workbench/rig/assets/rig-13/accessory.png` | 7484 | `ea014458056cbe7468dc43c47972b24a` |
| `ui2-workbench/rig/assets/rig-13/base.png` | 215151 | `75fe714d4e5865829df8fe28f7215c89` |
| `ui2-workbench/rig/assets/rig-13/eyeL.png` | 15164 | `ad6cbc650e096917849fd494ccac4cd4` |
| `ui2-workbench/rig/assets/rig-13/eyeR.png` | 14421 | `4c4b886a6c62f5d19000747b6880f500` |
| `ui2-workbench/rig/assets/rig-13/mouth.png` | 8472 | `82fd919c24385e834b29a01b85575636` |
| `ui2-workbench/rig/assets/rig-13/rig.json` | 1105 | `d7fd99cc44bc1783f3df6390fafe1bec` |
| `ui2-workbench/rig/assets/rig-14/accessory.png` | 33432 | `46864b7ca6e4b5adb6b9de9284622d49` |
| `ui2-workbench/rig/assets/rig-14/base.png` | 177639 | `832d44641d7310708c2b3ca45af97801` |
| `ui2-workbench/rig/assets/rig-14/eyeL.png` | 13215 | `1ce35951f1ac91018a8dff49a9d4f449` |
| `ui2-workbench/rig/assets/rig-14/eyeR.png` | 12705 | `1d917341b974340e71436d934b337a9f` |
| `ui2-workbench/rig/assets/rig-14/mouth.png` | 5981 | `3f0bff27768bdc71d1581392bb81755c` |
| `ui2-workbench/rig/assets/rig-14/rig.json` | 1105 | `227eed9341408efd3d2ce9fddd12edc5` |

### design/（3 文件）— 设计文件（tokens.json 为 ui2 :root 生成镜像，见 §4 末注）

| 文件 | 字节 | md5 |
|---|---:|---|
| `design/VISUAL-SPEC.md` | 2399 | `071ca0e372cbc77cd652199dbbcc1684` |
| `design/tokens.json` | 2791 | `ad37c9d291ee8c43fa601f6590972ef4` |
| `design/site/index.html` | 2748 | `370afddf0cef62448cea3b39e57bcbfc` |

### assets/（1 文件）— 应用图标

| 文件 | 字节 | md5 |
|---|---:|---|
| `assets/jarvis.ico` | 88336 | `a55d4ddb9059726084e2a3b6bf01989c` |

另：`FRONTEND-CANON.md` 163796 字节 md5 `b84690b0b3e3449fcc7af0358cc83515`（前端正典登记，冲突时以它为准）。
前端源合计 141 文件（+ FRONTEND-CANON.md）。

## 4. Design Tokens 实测提取（源自 ui2 CSS 变量，不自创）

来源：`ui2-clean/index.html` `:root` 块，共 84 个变量，逐字提取如下。单浅色主题（无 data-theme、无深色变量组）；无 @font-face 网络字体。

### 颜色·纸面与墨

| 变量 | 值 |
|---|---|
| `--paper` | `#f4efe4` |
| `--panel` | `#fffdf7` |
| `--raised` | `#ffffff` |
| `--surface-selected` | `#f7ead2` |
| `--surface-chip` | `#efe6d2` |
| `--on-ink` | `#f7ead2` |
| `--on-accent` | `#ffffff` |
| `--ink` | `#26231c` |
| `--ink2` | `#5c5648` |
| `--ink3` | `#6f6958` |
| `--line` | `#e6ddc9` |
| `--border-strong` | `#d8cbaa` |
| `--panel-glass` | `rgba(255,253,247,.94)` |
| `--panel-glass-soft` | `rgba(255,253,247,.8)` |
| `--scrim` | `rgba(38,35,28,.45)` |
| `--scrim-soft` | `rgba(38,35,28,.42)` |

### 颜色·强调与语义

| 变量 | 值 |
|---|---|
| `--amber` | `#9d5a17` |
| `--amber2` | `#e8a04c` |
| `--focus-ring` | `#a65210` |
| `--green` | `#1f7a4a` |
| `--blue` | `#2b6396` |
| `--red` | `#a93226` |
| `--err-ink` | `#c0392b` |
| `--note-ink` | `#7a5fd0` |
| `--status-neutral` | `#c9c2ae` |
| `--status-tool` | `#7a6fd0` |
| `--conn-neutral` | `#8a8f98` |
| `--conn-testing` | `#d98a1f` |

### 颜色·消息种类

| 变量 | 值 |
|---|---|
| `--kind-info` | `var(--blue)` |
| `--kind-approval` | `var(--amber)` |
| `--kind-error` | `var(--red)` |
| `--kind-done` | `var(--green)` |
| `--kind-approval-bg` | `#fff7e8` |
| `--kind-error-bg` | `#fdf0ee` |
| `--kind-result-bg` | `#effaf2` |

### 颜色·电脑区 comp

| 变量 | 值 |
|---|---|
| `--comp-bg` | `#fffdf7` |
| `--comp-panel` | `#f4efe4` |
| `--comp-ink` | `#26231c` |
| `--comp-muted` | `#6f6958` |
| `--comp-screen-a` | `#faf6ea` |
| `--comp-screen-b` | `#efe6d2` |
| `--comp-danger` | `#c6453a` |
| `--comp-overlay` | `rgba(38,35,28,.06)` |
| `--comp-overlay-soft` | `rgba(38,35,28,.04)` |
| `--comp-overlay-strong` | `rgba(38,35,28,.07)` |
| `--comp-line` | `rgba(38,35,28,.08)` |
| `--stream-top` | `#faf6ea` |

### 间距 sp

| 变量 | 值 |
|---|---|
| `--sp-1` | `4px` |
| `--sp-2` | `8px` |
| `--sp-3` | `12px` |
| `--sp-4` | `16px` |
| `--sp-5` | `20px` |
| `--sp-6` | `24px` |
| `--sp-8` | `32px` |
| `--sp-10` | `40px` |

### 字号 fs

| 变量 | 值 |
|---|---|
| `--fs-10` | `10px` |
| `--fs-11` | `11px` |
| `--fs-12` | `12px` |
| `--fs-13` | `13px` |
| `--fs-row-name` | `14px` |
| `--fs-15` | `15px` |
| `--fs-17` | `17px` |
| `--fs-20` | `20px` |
| `--fs-24` | `24px` |
| `--fs-28` | `28px` |

### 行高 lh

| 变量 | 值 |
|---|---|
| `--lh-tight` | `1.2` |
| `--lh-snug` | `1.35` |
| `--lh-normal` | `1.5` |
| `--lh-relaxed` | `1.65` |

### 圆角 rd

| 变量 | 值 |
|---|---|
| `--rd-8` | `8px` |
| `--rd-12` | `12px` |
| `--rd-16` | `16px` |
| `--rd-20` | `20px` |
| `--rd-24` | `24px` |
| `--rd-pill` | `99px` |
| `--r` | `var(--rd-16)` |

### 阴影

| 变量 | 值 |
|---|---|
| `--shadow-float` | `0 18px 50px rgba(80,60,20,.16)` |
| `--shadow-card` | `0 8px 24px rgba(80,60,20,.07)` |

### 动效

| 变量 | 值 |
|---|---|
| `--dur-fast` | `120ms` |
| `--dur` | `180ms` |
| `--dur-slow` | `240ms` |
| `--dur-drawer` | `200ms` |
| `--dur-scrim` | `150ms` |
| `--ease-out` | `cubic-bezier(.22,1,.36,1)` |

- 字体：全局 `*{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}`（ui2-clean/index.html 第 38 行实测）；无网络字体、无等宽字体栈声明。
- 图标：内联 SVG（index.html 内 `<svg` 16 处）+ PWA 图标 `ui2-clean/icons/icon-192.png` / `icon-512.png`（manifest any+maskable，theme/background `#f4efe4` 与 --paper 一致）+ `assets/jarvis.ico`；吉祥物图为内嵌 data:image（AVATARS src）+ rig 分层 PNG。
- 注（2026-12-19 分片 B 已处置）：本节 :root 84 变量为 Design Tokens 唯一权威；`design/tokens.json` 已改为其生成镜像（`scripts/generate_design_tokens.py --check` 守漂移，禁手改）。旧 console 世代 `--jarvis-*` 值（白底/浅灰卡/橙 #E8821E）在 `console-src/src/styles/tokens.css` 与 `design/site/index.html` 冻结不变（外观零变化），非设计权威，随旧控制台退役登记串行删除。

## 5. 吉祥物家族 ID 定版（14 + 本体）

来源：`ui2-clean/index.html` AVATARS 数组 + `ui2-workbench/rig/assets/rig-NN/rig.json`；ID 校验正则 `^jarvis-family-(0[0-9]|1[0-4])$`（AVATAR_ID_RE 实测）。

| ID | 名称 | 特征 | rig 资产 |
|---|---|---|---|
| `jarvis-family-00` | 贾维斯本体 | Jarvis 本体，固定绑定，员工不可选 | `rig/assets/rig-00/` |
| `jarvis-family-01` | 智者围巾 | 琥珀围巾 · 圆框金镜 | `rig/assets/rig-01/` |
| `jarvis-family-02` | 耳机工程师 | 青蓝耳机 | `rig/assets/rig-02/` |
| `jarvis-family-03` | 蝴蝶结伙伴 | 珊瑚蝴蝶结 · 腮红 | `rig/assets/rig-03/` |
| `jarvis-family-04` | 星徽队长 | 藏青帽 · 金星徽 | `rig/assets/rig-04/` |
| `jarvis-family-05` | 新芽研究员 | 新芽 · 绿色领巾 | `rig/assets/rig-05/` |
| `jarvis-family-06` | 贝雷画家 | 薰衣草贝雷帽 · 画笔 | `rig/assets/rig-06/` |
| `jarvis-family-07` | 怀表财务 | 天蓝领结 · 金怀表 | `rig/assets/rig-07/` |
| `jarvis-family-08` | 探险斥候 | 探险帽 · 指南针 | `rig/assets/rig-08/` |
| `jarvis-family-09` | 耳罩歌者 | 紫色耳罩 · 音符 | `rig/assets/rig-09/` |
| `jarvis-family-10` | 遮阳运营 | 鼠尾草遮阳帽 · 记录板 | `rig/assets/rig-10/` |
| `jarvis-family-11` | 珍珠守护 | 珍珠发饰 · 爱心腮红 | `rig/assets/rig-11/` |
| `jarvis-family-12` | 工匠伙伴 | 石墨鸭舌帽 · 扳手 | `rig/assets/rig-12/` |
| `jarvis-family-13` | 星际领航 | 透明宇航头盔 · 金星徽 · 火箭臂章 | `rig/assets/rig-13/` |
| `jarvis-family-14` | 晨光厨师 | 厨师帽 · 珊瑚领巾 · 金打蛋器 | `rig/assets/rig-14/` |

每款 rig 5 层（base/accessory/eyeL/eyeR/mouth）+ rig.json，13 状态动画类 `mascot-anim-*`（idle/listening/thinking/planning/working/tool/awaiting/waiting-input/blocked/completed/error/paused/offline/collaborating，动画类唯一式 `mascot-anim-waiting-input`（2026-12-19 分片 B 收敛，旧下划线式已删；状态值仍为 `waiting_for_input`））。

## 6. 截图基线登记（复用 fe4 合并版双端复拍，不重复拍）

- 目录：`~/workspace/jarvis-2.0-programme/shots-frontend-five4-merged-20261219/`（仓库外证据目录，本清单登记 md5 锁定；REPORT.md 为拍摄报告）
- 对象：590cb665 ui2-clean/index.html file:// 原型态；工具 Playwright chromium_headless_shell-1255；桌面 1440x900 / 手机 390x844；脚本 verify_merged.py + verify_chat_probe.py；双端零 pageerror。
- 与基线等价性：见 §1（前端树逐字节一致）。

共 54 张（桌面 27 + 手机 27）：

| 截图 | 尺寸 | 字节 | md5 |
|---|---|---:|---|
| `desktop1440-01-empty.png` | 1440x900 | 19112 | `c9738088f6d92f96ff3d5ae798cb882d` |
| `desktop1440-02-create-form.png` | 1440x900 | 131095 | `118d89fc433d02b5fbce1f66f7e833b4` |
| `desktop1440-03-after-create-chat.png` | 1440x900 | 146967 | `59e31764df805b0f3dbaf904c753f9c3` |
| `desktop1440-04-chat-send.png` | 1440x900 | 146967 | `59e31764df805b0f3dbaf904c753f9c3` |
| `desktop1440-05-menu.png` | 1440x900 | 158287 | `c237662552b11d9fa39eb9b250cea61e` |
| `desktop1440-06-org.png` | 1440x900 | 49234 | `d6cb85258e339ca9daca7856e432362b` |
| `desktop1440-07-create-space.png` | 1440x900 | 52134 | `8789c0c519a6f01aa6cf7d95b7e756ed` |
| `desktop1440-08-company-stage.png` | 1440x900 | 118610 | `8fa94b52b9144e688a17cfef98c65fbf` |
| `desktop1440-09-stage-task.png` | 1440x900 | 116684 | `d479168a607f39c8f7d010e845bc6e83` |
| `desktop1440-10-stage-msg.png` | 1440x900 | 115569 | `ec36a089fa47f5a7a1ff4685d48d971a` |
| `desktop1440-11-space-page.png` | 1440x900 | 45363 | `01bc28ee6b191f86bcd8aeffb343e9ad` |
| `desktop1440-12-settings-general.png` | 1440x900 | 112192 | `d79769a8214138d39edd157a0a7e6cc0` |
| `desktop1440-13-settings-prototype.png` | 1440x900 | 126996 | `616df9d2546562e8e195f7fbf0f0bb95` |
| `desktop1440-14-settings-bot.png` | 1440x900 | 108281 | `092409a39b331598c99f46558ac11b18` |
| `desktop1440-14-settings-perm.png` | 1440x900 | 68834 | `6881e78f1e3e85b2b81d6f5cba61879c` |
| `desktop1440-14-settings-usage.png` | 1440x900 | 75602 | `872d814109c3b8bf41526f361e09680e` |
| `desktop1440-14-settings-vaultgroup.png` | 1440x900 | 124080 | `97a8e7467172d55330dfc5f849602bfe` |
| `desktop1440-15-work.png` | 1440x900 | 46533 | `7fb0e05258cacbab7f1290d5598be51c` |
| `desktop1440-16-apps.png` | 1440x900 | 152367 | `70b2ee07d3743d9a6f4ad64d3effab30` |
| `desktop1440-17-skills.png` | 1440x900 | 100329 | `374977121f8a6852b3c55daa51103c9b` |
| `desktop1440-18-tools.png` | 1440x900 | 81207 | `289cafa35f58bf6be9ab498c49fdbc4b` |
| `desktop1440-19-models.png` | 1440x900 | 88336 | `80a0fa0683bc049b8267eefb1989a673` |
| `desktop1440-20-vault.png` | 1440x900 | 76083 | `34e1666928846a869f972f26127f42a0` |
| `desktop1440-21-vault-entry.png` | 1440x900 | 92230 | `52f6001ea7d7dd7ac555558608bb795a` |
| `desktop1440-22-reload-oldstate.png` | 1440x900 | 146967 | `59e31764df805b0f3dbaf904c753f9c3` |
| `desktop1440-23-chat-real.png` | 1440x900 | 157637 | `814a3c76bdc369d7e4ab625144a24733` |
| `desktop1440-24-settings-bot-reminder.png` | 1440x900 | 108515 | `94194861d239f4306a028c149e67a8d0` |
| `mobile390-01-empty.png` | 390x844 | 15879 | `ddaadedf21299ee335abb19449a535a8` |
| `mobile390-02-create-form.png` | 390x844 | 150716 | `85b8e9079eabe8c4c8a23380ca0f9d3d` |
| `mobile390-03-after-create-chat.png` | 390x844 | 36852 | `82f0069014468ec02e3193d22287b122` |
| `mobile390-04-chat-send.png` | 390x844 | 24900 | `97ac5c6f85306a6eb53c36937d510443` |
| `mobile390-05-menu.png` | 390x844 | 40858 | `d00b5e65800575b8a01f64108bfba449` |
| `mobile390-06-org.png` | 390x844 | 22228 | `6b8b8831aca4cebc2d3fffbb0088c7e4` |
| `mobile390-07-create-space.png` | 390x844 | 21785 | `07e5a0aa25c2e4d0cbbb2ad39467cf89` |
| `mobile390-08-company-stage.png` | 390x844 | 58703 | `203e1936798ed9d2e7b6e10ba9f5a4dd` |
| `mobile390-09-stage-task.png` | 390x844 | 57956 | `e23664e719acddb4be21446c4d9fa472` |
| `mobile390-10-stage-msg.png` | 390x844 | 60924 | `8659e0b7d83c4902fa2985781244f87c` |
| `mobile390-11-space-page.png` | 390x844 | 19518 | `f661f33689ecff3fb55d01a14e76686a` |
| `mobile390-12-settings-general.png` | 390x844 | 39825 | `4f80fc479d6a5d574db65d33fdf9a8b8` |
| `mobile390-13-settings-prototype.png` | 390x844 | 63808 | `ee480f708366bd948a790b88ff47cb1a` |
| `mobile390-14-settings-bot.png` | 390x844 | 56126 | `2ebe01bfab0d73a654a8123f1038d4cf` |
| `mobile390-14-settings-perm.png` | 390x844 | 41972 | `513c19f31ac4474c3a4c8f385f6bc431` |
| `mobile390-14-settings-usage.png` | 390x844 | 50262 | `05bf0a832c70703d7176715fbc6a3edf` |
| `mobile390-14-settings-vaultgroup.png` | 390x844 | 61515 | `8d845c725179cdf3cd217b6d2f802068` |
| `mobile390-15-work.png` | 390x844 | 19368 | `1dcfee3078fafae4fcb214641433942e` |
| `mobile390-16-apps.png` | 390x844 | 75031 | `62666b420225b3cc5ad76959630005fd` |
| `mobile390-17-skills.png` | 390x844 | 50310 | `d1822dddf8204d1ab49ad95a0d68cb8a` |
| `mobile390-18-tools.png` | 390x844 | 49474 | `bb2ad080d300027e9e0c53c999c06c2a` |
| `mobile390-19-models.png` | 390x844 | 50634 | `e4ab3846059a27f0e2f02053e9849573` |
| `mobile390-20-vault.png` | 390x844 | 45877 | `0945213ba357c3a81b58f7a8f38a75c9` |
| `mobile390-21-vault-entry.png` | 390x844 | 63857 | `11c32c0b123a570e9f8155a76d7d044d` |
| `mobile390-22-reload-oldstate.png` | 390x844 | 24900 | `97ac5c6f85306a6eb53c36937d510443` |
| `mobile390-23-chat-real.png` | 390x844 | 43759 | `dbf970c61f273212e3cbfff1741bcfc5` |
| `mobile390-24-settings-bot-reminder.png` | 390x844 | 56126 | `2ebe01bfab0d73a654a8123f1038d4cf` |

### 截图缺口核销（2026-12-19 补拍完成，shots4）

原 8 缺口已全部补拍核销：审批卡弹窗（35，另加开放全部权限确认弹窗 36）、连接模型订阅 OAuth 面（27）、删除/归档二次确认弹窗（29/28）、通知铃面板（26）、宫格展开面板（25）、Living 舞台全幅+元素特写（30/31；实测无全屏按钮，特写为 .ls-stage 元素截图）、旧状态+干净状态双态对照组（33/32，md5 与基线 22/01 逐字节相同）、真实后端连接态（34，e060a274 src.gateway + JARVIS_UI2_DIR=ui2-clean，mode=live，桌面建员工手机同数据）。

- 目录：`~/workspace/jarvis-2.0-programme/shots-visual-baseline-gap-20261219/`（REPORT.md 为拍摄报告；verify_gap.py 原型态 18 张 + verify_live.py 真后端 6 张；桌面 1440x900 / 手机 390x844，同造数小衡/市场部，双端零 pageerror）。
- 审批卡为真后端 pending 审批单卡面：开放全部权限确认（36）后敏感类 communication/send_email evaluate(create_request) 建单，permApprovalCards()=1。手机 34 与 35 同哈希（打开聊天时卡已在框），如实登记。
- diff 工具自测 PASS（同图 0 / 扰动 0.007716）。

共 24 张（桌面 12 + 手机 12）：

| 截图 | 尺寸 | 字节 | md5 |
|---|---|---:|---|
| `desktop1440-25-grid-pop.png` | 1440x900 | 156527 | `f791bedb067ae9892b75652383b57eb3` |
| `desktop1440-26-notify-panel.png` | 1440x900 | 154606 | `0c4c2c2aa2acfe8cb4d8ca743f7caff2` |
| `desktop1440-27-models-oauth.png` | 1440x900 | 106253 | `cede24b9ab5dc4ff40bf55a4c1caf23e` |
| `desktop1440-28-archive-confirm.png` | 1440x900 | 106304 | `e9b6092cba60e3e18fe678a179abdcfa` |
| `desktop1440-29-delete-confirm.png` | 1440x900 | 104951 | `acfb1d6f028c408dbeeccac6582d93c1` |
| `desktop1440-30-living-stage-full.png` | 1440x900 | 110838 | `8d45e3d0ef1419b19a5ea3cb4e92964f` |
| `desktop1440-31-living-stage-closeup.png` | 828x256 | 23900 | `ad3bc9d26ffe1fa9806cec8fb9a1cf90` |
| `desktop1440-32-dualstate-clean.png` | 1440x900 | 24011 | `286faf03372b0465519eddf645c03c12` |
| `desktop1440-33-dualstate-oldstate.png` | 1440x900 | 146967 | `59e31764df805b0f3dbaf904c753f9c3` |
| `desktop1440-34-live-backend-chat.png` | 1440x900 | 175980 | `2c9e4de94508f108f5763a6ad884aea8` |
| `desktop1440-35-approval-card.png` | 1440x900 | 183316 | `60b5e064064d3075cb8f3d765a36b7aa` |
| `desktop1440-36-grant-all-confirm.png` | 1440x900 | 191411 | `76dfc58d6f0e81aad32dc96b7f8e60b5` |
| `mobile390-25-grid-pop.png` | 390x844 | 24928 | `c83cce1875aeb6d93136d3e2fabbadd6` |
| `mobile390-26-notify-panel.png` | 390x844 | 32883 | `7bc2dc31738404495f28ee8c46e87d1f` |
| `mobile390-27-models-oauth.png` | 390x844 | 58614 | `85148554a20a46dd518090133dc7a8c9` |
| `mobile390-28-archive-confirm.png` | 390x844 | 56450 | `3729b72a5ddcf89485aeab1bb734d455` |
| `mobile390-29-delete-confirm.png` | 390x844 | 55642 | `91e9070132a60ab2fd7aec7dbc9203eb` |
| `mobile390-30-living-stage-full.png` | 390x844 | 58632 | `49c84273c3b94db21b7ec0a71df63051` |
| `mobile390-31-living-stage-closeup.png` | 356x284 | 20450 | `e70f9b6f4f16e33c619c6b4e41a1544e` |
| `mobile390-32-dualstate-clean.png` | 390x844 | 15879 | `ddaadedf21299ee335abb19449a535a8` |
| `mobile390-33-dualstate-oldstate.png` | 390x844 | 24900 | `97ac5c6f85306a6eb53c36937d510443` |
| `mobile390-34-live-backend-chat.png` | 390x844 | 59621 | `1e5626719ef04c518962ad0a87a74266` |
| `mobile390-35-approval-card.png` | 390x844 | 59621 | `1e5626719ef04c518962ad0a87a74266` |
| `mobile390-36-grant-all-confirm.png` | 390x844 | 63933 | `12332b21bb999179a6f79ce9c6d381a0` |

### 第五批双端复拍 diff 登记（2026-12-19，visual-baseline/fifth-20261219）

- 基线：integration `72977908`（隔离 sparse worktree，分支 `visual-baseline/fifth-20261219`）；对象 `ui2-clean/index.html` file:// 原型态，Playwright chromium_headless_shell-1255，桌面 1440x900 / 手机 390x844，同造数小衡/市场部、同动作序列（verify_merged 口径，仅保存关键页），双端零 pageerror。
- 目录：`~/workspace/jarvis-2.0-programme/shots-visual-fifth-20261219/`（14 张：双端 01 空态 / 02 创建 / 05 菜单 / 12 设置-通用 / 14 设置-用量 / 16 连接应用 / 19 连接模型；verify_fifth.py + verify.log + REPORT.md）。
- diff 口径 §7：`scripts/frontend_gates.py visual`（像素口径承本节）通道差 >8 计变化像素，单张变化占比 <=0.1% PASS；工具自测 PASS（同图 0 / 扰动 0.007716）。结果 12/14 PASS，其中 10 张与基线 md5 逐字节相同（05 菜单、12 设置、16 连接应用、19 连接模型双端 + 手机 01 空态、14 用量）；桌面 14 用量像素 diff=0（仅 PNG 编码字节差）、手机 02 创建变化占比约 0（吉祥物动画帧差）均 PASS。
- 2 张 FAIL 为他线合法改动、非外观回归：桌面 01 空态变化占比 0.010498、桌面 02 创建 0.001015，根因 fe5 `784f18c2`（已入 integration）「empty-state session tools hidden with chat-top」——无员工空态隐藏会话/搜索消息/导出/共享话题工具条，创建弹窗背景同因。形态定版（菜单工作/组织架构/连接模型/设置、用量只在设置、左栏一行、底部连接应用/工具/技能、吉祥物家族 14）双端实测不变。
- 手机流程差登记：同 fe5 `784f18c2`「Mobile create enters chat via pick()」——手机创建后直达聊天（基线版停在列表），复拍脚本先返回列表再开吉祥物菜单，05 菜单图与基线逐字节相同；非缺陷，不改外观。
- 基线表刷新：上表 4 行 md5/字节已按本次复拍实测刷新（桌面 01/02、桌面 14 用量、手机 02 创建）；02 创建图含吉祥物动画，md5 随帧微变，以像素 diff 占比为判定准绳。§3 前端源文件表在 `72977908` 树实测 141/141 零漂移（f15897ff 已刷新），本批不改。
- 注：复拍期间 integration 已前进至 `01941d81`（fe6 合入，ui2 有改动），本批按派单基线 `72977908` 出报告；fe6 形态由其线/串行合并时按 §7 再复拍 diff，本批不追赶移动靶、不改外观。

## 7. 替换前后对照流程（修复门）

任何底层替换/升级（开源引入、组件替换、CSS 清理、islands 重构）合并前必须：

1. 同尺寸复拍：桌面 1440x900 + 手机 390x844，与 §6 同脚本口径（verify_merged.py 全按键流程）、同造数顺序、同入口形态（file:// 原型态或同一后端种子数据），双端零 pageerror。
2. 像素对照常驻门：`python3 scripts/frontend_gates.py visual`（桌面1440/手机390 同场景截图对 frontend/gates/visual-baseline/ 基线逐像素对比，阈值：通道差 >8 计变化像素，单张变化占比 <=0.1% 为 PASS；缺失/多余/尺寸不一致/基线未登记改动直接 FAIL 并阻断合并，CI frontend-gates job 常驻）。基线更新只能 `--update-baseline --reason <原因>` 并登记 REGISTER.md。自测：`python3 scripts/frontend_gates.py self-test`。旧散落工具 docs/visual-baseline-diff.py 已并入该门并删除（2026-12-19 fe-suggest-d 分片A）。
3. 非预期变化修复门：任一 FAIL 图先定位到组件/CSS 变量级根因并修复，复拍复比至全 PASS 才可合并；确属 Hughes 批准的形态变更，须先更新本清单 + 新 tag（新日期后缀）再合并，禁止先改外观后补登记。
4. Tokens 对照：替换后复提取 ui2 :root 变量与 §4 逐项比对，变量增删改值均须在合并说明中逐项交代。
5. 吉祥物对照：AVATARS 14 ID + rig-00..14 资产 md5 与 §3/§5 比对，ID/名称/图不变。

## 8. 保护规则（重申）

- 禁改工作台外观、禁搬他家整套界面/导航/主题/品牌；组件适配 Design System（§4）。
- 重大设计变更先经 Hughes 批准（五件套报批），批准后更新基线再实施。
- 禁动固定名工作台文件、staging、releases/latest；禁正式发布（本基线批不发布）。
- 本 tag/分支只作对照锚点，不作发布物、不作自动更新基线。
