# 全站逐键点击审计 b77 第三轮（Hughes 正式令 2026-12-27）
查者缺陷五修：手机设置高亮误导/设置卡断行/左栏截断/米黄清爽/手机说明去重。
- 高亮根因：renderNav 按 .view.on 猜、openTab 内部 show(work-tasks) 改写；修 __jcNavCur 单源=所点入口，openTab 后按页签定高亮。真点双端五入口高亮全对（日历亮日历、手机工作/日历有高亮）。
- 米黄：paper #eae1cd→#f4f6f8 冷浅，panel 白，chip/selected/line 冷灰蓝，棕只留主按钮。
- 左栏：图标 36、space-sel 保底 104，「全部空间」不截断。
- 设置卡：实验/模板 grid 纵排等高，状态整行 nowrap 不折。
- 手机说明：欢迎只一句，删三步段与重复 p。
真浏览器双端五入口逐个点截图 click-audit-b77/，overflow 0 pageerror 0。独立查者复点已派。
未查完如实：全部弹窗/下拉/开关、满态/报错/深色/英文/缩放、真后端账号、Windows/GPU、Hughes 视觉验收。
## 全页五看（Hughes 令升级）
九页（日历/工作/组织架构/连接模型/设置/连接应用/技能/工具/聊天渠道）页头/页中/页尾五看：逻辑/美观/空白/重复/合理。截图 click-audit-b77/page-*.png，标题 top 统一 60px、overflow 0、pageerror 0。
- 页头：收紧统一（padding16/24、标题22、宽1180），内容上提。
- 页中：卡片纵排等高（设置/模板/渠道），连接键右下齐；清爽底。
- 页尾：底栏标签完整；file:// 懒包失败 toast 跨页残留为打开方式产物，单文件/http 待复测登记。
- 查者缺陷续修：手机日历高亮（phShow/openTab 锁）、手机菜单补✓、触摸 hover 假高亮关。
未查完：满态/报错/深色/英文/缩放逐键、真后端、Windows/GPU、Hughes 视觉验收。
