"""F 组（0.4.6）共享小工具：可选引擎的\"没装就如实说\"错误类型。

语音（faster-whisper / Kokoro）、OCR（RapidOCR）、日历（icalendar /
caldav）都是**可选依赖**：没装、模型文件没下载时，调用方必须返回
503 + 中文原因 + 安装提示，绝不能编一个结果出来。这个错误类型就是
三处共用的载体。
"""

from __future__ import annotations

from .env_compat import platform_data_dir


# 数据目录唯一权威 src.common.env_compat.platform_data_dir；
# 本名保留为别名身份（backend-five20 分片 B 删薄包装）。
data_dir = platform_data_dir


class EngineUnavailableError(RuntimeError):
    """引擎没装 / 模型文件没下载：如实报 503，不编结果。

    ``detail`` 是给用户看的中文原因；``install_hint`` 是下一步怎么做
    （装哪个包、模型去哪下、放哪），前端原样展示。
    """

    def __init__(self, detail: str, install_hint: str = "") -> None:
        super().__init__(detail)
        self.detail = detail
        self.install_hint = install_hint
