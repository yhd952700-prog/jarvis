# 第一份执行质量基线报告2026-12-31
有据数：通知610全失败0成功；CI终态52964883168 failure39 success8 128unique FAILED（395→303→128）；worktree383脏113真保护61小脏121文件假脏分类见EP08；skills602中89不自动触发journal8仅1提；调查9线完成开发测试集成主人验收0；备份恢复树22445一致。
指标：同类重复—配套漏同批为最高频同类（通知610约12类workflow反复触发，精确同根因次数未测）；首次根因定位准确率未测（无逐次记录）；修复后回归失败未测（多本地修待终态）；错误命令重复未测；环境不完整失败占比未测（plugins/collection/超时属环境配套，128中精确占比未测）；引入新缺陷未测；测试实际一致性—ready503假绿1例已确认；Reviewer发现数未测（机制今日建立）；再发率未测；重复劳动—ci与ci-cd双跑32分片已确认1例。
结论：基线以未测为主不编数；今日起每工单记录上述字段，下轮报告出率。阻塞：programme目录写失败Disk quota exceeded（/home 91% 14G avail，用户配额满），四文件暂存/tmp/jarvis-self-correction/，配额缓解后原样落programme再入基线根，未假报落盘。
Skill pstack poteto prove-it-works+Superpowers systematic-debugging+Ponytail；工具write/exec df实测配额。
