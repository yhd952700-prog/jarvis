# FILE-CHECK-C 2026-12-28

文件残留影子/evil/一致性形状续批（首批已判定面未重做，b 停线续做）。
判定归唯一权威 `src/common/file_value.py`，principal 委托
principal_names、路径组件委托 path_value，不另立副本。
24 家嘲讽常开到变态真狠；本批还账点：文件身份换个拼写就是
第二个、回滚能把文件种进别人私有区。

## 真缺陷与修复
1. space_id 大小写影子双份、con/shared/accounts 保留段、evil str
   照骑。现 exact str、折小写同一身份、保留段拒绝、尾连字符拒绝。
2. principal ADS/编码/CON/尾点/agent 命名空间/PUA/行首标记/
   secret+拆分 secret 照骑第二 owner。现 principal+组件双判定；
   café/中文/邮箱保留，human: 折 canonical。
3. area evil __eq__ 冒充、row evil dict 钩子。现 exact 判定/副本。
4. manifest 穿越/绝对/secret/CON/ADS/编码穿越/重复/无界 JSON
   照骑。现 judged_relpath 逐组件判定、有界、去重。
5. parse inner `..`/编码穿越照回、Spaces 大小写影子读普通路径
   绕 Space 门、owner ADS/CON。现 inner 判定、影子 invalid。
6. 目录构造器穿越身份直拼；rollback shared 把 accounts/.data
   种回工作区根；copy 存储影子（a.db 空格/a.db:ads/-journal）
   照复制、非普通文件可挂 copy。现构造器判定 fail-closed、
   回滚跳保留根、存储影子判定、只复制普通文件；迁移 manifest
   并集去重。

## 验证
守卫 tests/test_file_check_c_20261228.py 先红 6 后绿 6；窄回归
file 首批+c+role-c+migrate 27 passed + migrate 2（扩 sparse
sidecar 后绿，初红为稀疏树缺 sidecar 基线；--noconftest 高载
标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。
premerge 脚本不在稀疏树未跑如实。

## 残留/未验
存量坏行读面跳过不回写不删（Hughes 已批删，须备份+清单+CI
绿轮）。部署注意：大写 space_id 折小写同一身份，保留段/
ADS/编码 owner 与 manifest 穿越今后拒绝，目录构造器垃圾身份
抛 ValueError。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
