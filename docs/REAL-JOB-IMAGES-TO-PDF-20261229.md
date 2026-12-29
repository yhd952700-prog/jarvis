# 真活第十四件: images to-pdf
入口 `python -m src.cli images to-pdf --src <文件夹> --out <输出.pdf>`
Pillow(HPND, pyproject+NOTICE已声明)直接多页PDF编码, 零复制零新依赖, 判定层0.
名序一图一页原生尺寸, 透明压白底, 坏图记failed不造假页, 非图skipped, 无可合成拒绝空PDF, 输出在源内/非.pdf拒绝, 上限500, 旁置manifest逐文件sha256/尺寸/页号+输出sha256.
前端入口仍欠随工作台线(不撞workbench-ui单例). 未验CI终态/全量conftest/Windows/Hughes目检.
