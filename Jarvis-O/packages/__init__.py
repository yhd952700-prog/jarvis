"""jarvis_x — JARVIS X 十源 packages 层包根.

连字符导入屏障的解法：pyproject.toml 以 ``package-dir`` 把本目录
（``Jarvis-O/packages``）映射为可分发的 ``jarvis_x`` 包，使
``import jarvis_x.agent`` 等价于 ``import packages.agent``。
"""

__title__ = "jarvis-x"
__version__ = "3.0.0"
