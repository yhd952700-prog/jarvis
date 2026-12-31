# CLICK-AUDIT B99 2026-12-27
- 成组: 左栏空名册 justify space-evenly 改 center+gap12px, 首页标题/说明/底注净距15/12px, 子页吉祥物/标题/说明/底注成一组居中, 不再全高均布拉散.
- 伪元素正文转DOM: 底注「员工名单将显示在这里」入 islands.tsx roster-empty-listnote (en词典已有), 工作卡底行「创建后，这里显示任务、审批与成果」入 task-island empty-state-note; 左栏预览行伪元素 (任务/审批/成果、空间/负责人/成员) 整删 (重复且日历串页), ::before/::after 实测 content none.
- 卡内部均布改成组: 欢迎卡/工作空卡/组织引导卡 justify center+gap16px, 欢迎卡内净距约32/28/40px (旧64/61), 工作卡标题/说明/按钮/底行净距24/32/16px.
- 手机组织链: 3药丸+2箭头五列一行, 箭头恢复可见, 药丸等高26px不折行 (旧中列61px高低不齐箭头全隐).
- 手机工作下半空: 空卡 min-height calc(100dvh-300px) 实测 y160 h544 bottom704/844, 内容成组居中, 下半屏不再全空.
- 逐页五看: 双端十页真点截图 click-audit-b99/ 20图, overflow0 pageerror0 面包屑逐页对, 量测见 audit.json; 独立查者报告 click-audit-b99-checker/REPORT.md.
- 预算: author 1449809/1450000 gzip 635267/640000 (注释裁短保标记, foundation内联同裁防漂移).
- 未验: 真账号/Windows/GPU/Hughes视觉/CI终态/满态多员工/浅色逐页. 不报查完.
