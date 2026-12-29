# 线4 真干活第二件:images webp 图片批量转 WebP(2026-12-29)
认账三问:①真接通(非判定层) ②能用开源就用:Pillow HPND 直接用,已声明 pyproject+NOTICE,零复制零新依赖,不自研编解码 ③真跑证据:守卫先红2后绿2,盲抽 converted=2 manifest sha256复算 True,盲抽抓到 docs_command 属性 bug 已修。
入口:python -m src.cli images webp --src <文件夹> --out <输出> [--quality 85];产物每图一份 .webp + manifest.json(源/产物 sha256、字节、尺寸、坏图记错不崩);输出在源内拒绝;上限500文件。
前端入口未接(撞 workbench-ui 单例,随工作台线接);老四条全欠。
七帽自嘲:150判定堆山猪拱砖,本批第二件真活;承诺真后端估计2026-12-31至2027-01-02挂墙不变。
