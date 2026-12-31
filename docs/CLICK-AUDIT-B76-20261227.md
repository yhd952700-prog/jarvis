# 全站逐键点击审计 b76 第二轮（Hughes 正式令 2026-12-27）

## 菜单 nav 空根因与修复（b75 缺陷核销）
- 根因：NavView 在懒加载 secondary-islands 包；file:// 动态
  import 被 CORS 拦，代理排队 renderNav 且 catch 吞失败，
  #nav 永远空、四入口点不到。单文件版有 blob 预置故正常。
- 修：导航移入首屏主包 frontend/src/workbench/nav-island.tsx
  唯一权威，org-stage 删 NavView/NAV/renderNav，宿主 renderNav
  直用 mountNavIsland。当前入口高亮+✓+aria-current（去向）。

## 本轮实做（真浏览器 headless shell）
- file:// 打开 ui2-clean，桌面 1440x900 + 手机 390x844，
  截图 ~/workspace/jarvis-2.0-programme/click-audit-b76/
  （home/menu/五入口落地各一 + audit.json）。
- nav 五入口（工作/日历/组织架构/连接模型/设置）双端可见；
  逐个点落地：工作→view-work、日历→view-work（日历页签）、
  组织架构→view-org、连接模型→view-models、设置→view-settings；
  手机工作/日历→view-chat。overflow 0，pageerror 0。
- 通知标签贴底被切：底栏 min-height 72 + 按钮 min-height 52 修。

## 布局/形状/去向全站换上（Hughes 06:51-52 三点头）
- 布局：左区 248、右区 320（展开 380）、中间主角给足；
  标题 24 粗、说明小淡、卡片网格 auto-fill 240 齐。
- 形状：弹窗/菜单/面板同圆角柔阴影、卡片同家、头像圆角方。
- 去向：菜单当前高亮+✓、面包屑父级淡当前粗、返回幽灵+Esc 保留。
- 三区四入口不动。对比文件更新为已换上版（your_files）。

## 逐页判 + 未查完（如实）
- 首页桌面/手机：仍不好看——背景米黄发灰未全站换底、
  手机说明重复三处未删净。登记续批，不报查完。
- 全部弹窗/下拉/开关逐个真点、满态/报错/深色/英文/缩放
  未跑完；独立查者复点本批已派，结果入 journal。
