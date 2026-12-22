# 视觉基线更新登记

基线只能经 `python3 scripts/frontend_gates.py visual --update-baseline --reason <原因>` 更新并在此登记；未登记改动被门阻断。

- 2026-12-20 HEAD 82723f8b 原因：fe-suggest-d分片A视觉回归常驻门首版基线（integration 82723f8b，桌面1440/手机390空态+创建）；文件：desktop1440-create.png sha256:d11f85cfd9a0, desktop1440-empty.png sha256:088ed0a643b0, mobile390-create.png sha256:f185349511cf, mobile390-empty.png sha256:c0c75c8cd1eb
- 2026-12-20 HEAD 82723f8b 原因：截图定格等待800ms改2200ms治手机创建弹窗滚动漂移假阳性；文件：desktop1440-create.png sha256:d11f85cfd9a0, desktop1440-empty.png sha256:088ed0a643b0, mobile390-create.png sha256:f185349511cf, mobile390-empty.png sha256:c0c75c8cd1eb
- 2026-12-21 HEAD a7b6bee8 原因：ci-g 定版恢复后工作台形态已变（右区/创建身份三段/吉祥物家族），旧基线2026-12-20未跟随；新基线取公开CI run 50856932287 Frontend Gates实拍artifact（桌面1440/手机390空态+创建，四图目检为定版正常界面；当前HEAD a7b6bee8与CI快照界面文件无差异），本地无Playwright Chromium故以CI实拍登记；文件：desktop1440-create.png sha256:6f639e63680b, desktop1440-empty.png sha256:959372b937ea, mobile390-create.png sha256:36ca953902d1, mobile390-empty.png sha256:d9132d1c3ff0
- 2026-12-22 HEAD 066a25303 原因：ci-m 身份三选一进组织组（175ea7702/e1136fddd 定版形态：身份标签+CEO链说明行）后创建弹窗形态变更，旧基线未跟随；新基线取公开CI run 51034379269 Frontend Gates实拍artifact（desktop1440-create/mobile390-create双图目检为定版预期：CEO/空间负责人/成员三选一、CEO默认选中、CEO管理所有空间负责人向Hughes汇报、吉祥物家族完整、无漂移；empty双图与旧基线哈希一致），本地无Playwright Chromium故以CI实拍登记（ci-g先例）；文件：desktop1440-create.png sha256:7a0dc5479e7e, desktop1440-empty.png sha256:959372b937ea, mobile390-create.png sha256:2dbaef1c8cef, mobile390-empty.png sha256:d9132d1c3ff0
