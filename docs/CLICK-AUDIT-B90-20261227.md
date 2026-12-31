# CLICK-AUDIT b90 2026-12-27
- 范围: 技能目录 602 条英文模式切英文名/说明/分类, 逐页五看(逻辑/美观/空白/重复/合理), 双端真点截图 click-audit-b90/, 独立查者复核。
- 修: 英文模式目录卡显示英文名(slug 标题化+缩略词表)/英文说明(词界截断加省略号)/英文分类, 分类芯片同步英文; 中文模式不变。源 skills-island.tsx + 双份 secondary-islands.js 同步(vite 缺失确定性替换, node --check 过)。
- 修: 技能卡长词溢出 overflow-wrap, chip 不撑破, 内置卡图标不溢出(b89 登记残留)。
- 未验: 真后端账号/Windows GPU/Hughes视觉验收/CI终态/满态多员工。
- 独立查者部分成立: 内置卡图标英文残词(On/items/day)已修 data-no-i18n 只留单字图标; 缩略词补 AWS/GitHub/ML/NLP/GraphQL/FFmpeg/PyTorch/E2E/i18n/a11y 等; 说明省略号前句号去重; chip 药丸收紧; 最终代码重拍双端技能页+中文页。
- 登记残留: 手机分类芯片多行占首屏(既有换行口径); 英文说明目录源截断100字, 卡面行钳仍中词省略; 左栏/组织等大面积空白既有。
