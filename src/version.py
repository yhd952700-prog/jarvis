"""产品版本号唯一来源。

安装器、payload、健康接口与启动日志都从这里取值；``pyproject.toml`` 与
安装器脚本在构建时由 ``packaging/build_windows_installer.ps1`` 校验一致性
（见 ``tests/test_version_consistency.py``）。手工分发的安装器
（``installer/jarvis-setup.nsi``、根目录 ``Install-Jarvis.ps1``）由
``packaging/inject_installer_version.py`` 在 staging 副本上按这里注入，
NSI 只留顶端一个 ``!define VERSION`` 注入点，PS1 安装时直接读这里——
两处均不写死版本号，改这里即改全包。
"""

APP_VERSION = "0.6.0"

__all__ = ["APP_VERSION"]
