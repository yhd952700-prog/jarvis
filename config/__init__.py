"""仓库配置包。

必须是常规包而非命名空间包：命名空间包在 sys.path 搜索中会输给
site-packages 里任何同名常规模块（config.py），CI 上
``from config.production.config import ...`` 因此报
``'config' is not a package``。本文件使仓库 config/ 成为常规包，
按 sys.path 顺序优先命中。
"""
