"""文档生成：reportlab/openpyxl/python-pptx 成熟核心单出口。

生成侧唯一权威见 :mod:`src.documents.generate`；解析侧仍走既有
``src/ai/knowledge/text.py``，生成与解析不双写、不互替。
"""

from .generate import generate_pdf, generate_pptx, generate_xlsx
__all__ = ["generate_pdf", "generate_pptx", "generate_xlsx"]
