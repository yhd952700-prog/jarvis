"""
Excel/Spreadsheet Plugin for Jarvis AI OS

Provides Excel file reading/writing, sheet manipulation,
cell operations, formula evaluation, and data validation.

Capabilities:
- read_excel: Read data from Excel files
- write_excel: Write data to Excel files
- list_sheets: List sheet names
- get_cell: Get cell value
- set_cell: Set cell value
- add_sheet: Add a new sheet
- validate_data: Validate cell data
- evaluate_formula: Basic formula evaluation
"""

import re
import csv
import zipfile
import xml.etree.ElementTree as ET

from src.common.spreadsheet_value import check_xlsx_zip_declared_size
from src.common.xml_parse import XmlParseError, parse_xml
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List, Tuple, Union
from dataclasses import dataclass, field
from pathlib import Path

from ..plugin_base import (
    BasePlugin,
    PluginMetadata,
    PluginStatus,
    PluginExecutionError,
)


@dataclass
class CellValue:
    """Represents a cell with its value and metadata."""
    value: Any
    row: int
    column: int
    cell_ref: str
    data_type: str  # "string", "number", "boolean", "date", "formula", "empty"
    formula: Optional[str] = None
    format: str = "general"


@dataclass
class SheetData:
    """Data from a single sheet."""
    name: str
    rows: List[List[Any]]
    headers: List[str]
    row_count: int
    column_count: int
    # 降级提示（R5-9）：损坏文件 / 缺失工作表等场景下，读取仍返回空结果
    # 但必须把原因写进 warnings，调用方不得把“空表”误读成“文件本身是空的”。
    warnings: List[str] = field(default_factory=list)


@dataclass
class ExcelInfo:
    """Information about an Excel file."""
    file_path: str
    file_size: int
    sheet_count: int
    sheet_names: List[str]
    total_rows: int
    total_cells: int


@dataclass
class ValidationResult:
    """Result of data validation."""
    is_valid: bool
    errors: List[Dict[str, Any]]  # {cell, row, col, type, message}
    warnings: List[Dict[str, Any]]
    valid_cells: int
    total_cells: int


class ExcelPlugin(BasePlugin):
    """Excel/Spreadsheet processing plugin.

    Supports reading/writing Excel files, sheet manipulation,
    cell operations, basic formula evaluation, and data validation.

    Example:
        plugin = ExcelPlugin()
        plugin.initialize()
        plugin.activate()

        data = plugin.read_excel("data.xlsx", sheet_name="Sheet1")
        print(data.rows)
    """

    SUPPORTED_FORMATS = [".xlsx", ".xls", ".csv", ".tsv"]

    def __init__(self) -> None:
        """Initialize the Excel plugin."""
        metadata = PluginMetadata(
            name="excel",
            version="1.0.0",
            description="Excel spreadsheet processing plugin",
            author="Jarvis AI OS Team",
            categories=["document", "data", "utility"],
            keywords=["excel", "spreadsheet", "xlsx", "csv", "data"],
            requires_internet=False,
            dependencies=[],
        )
        super().__init__(metadata)

        self._has_openpyxl: bool = False

    # ==================== Lifecycle Methods ====================

    def initialize(self, config: Optional[Dict[str, Any]] = None) -> bool:
        """Initialize the Excel plugin."""
        try:
            try:
                __import__('openpyxl')
                self._has_openpyxl = True
            except ImportError:
                self._has_openpyxl = False

            self._set_status(PluginStatus.INITIALIZED)
            return True
        except Exception as e:
            self._set_error(f"Initialization failed: {e}")
            return False

    def activate(self) -> bool:
        """Activate the Excel plugin."""
        try:
            self._set_status(PluginStatus.ACTIVE)
            return True
        except Exception as e:
            self._set_error(f"Activation failed: {e}")
            return False

    def deactivate(self) -> bool:
        """Deactivate the Excel plugin."""
        try:
            self._set_status(PluginStatus.INACTIVE)
            return True
        except Exception as e:
            self._set_error(str(e))
            return False

    def shutdown(self) -> bool:
        """Shut down the Excel plugin."""
        try:
            self._set_status(PluginStatus.SHUTDOWN)
            return True
        except Exception as e:
            self._set_error(str(e))
            return False

    def get_capabilities(self) -> List[str]:
        """Return the list of capabilities."""
        return [
            "read_excel",
            "write_excel",
            "list_sheets",
            "get_cell",
            "set_cell",
            "add_sheet",
            "validate_data",
            "evaluate_formula",
            "get_info",
        ]

    # ==================== Excel Methods ====================

    def read_excel(
        self,
        file_path: str,
        sheet_name: Optional[str] = None,
        has_headers: bool = True,
        start_row: int = 1,
        end_row: Optional[int] = None,
    ) -> SheetData:
        """Read data from an Excel file.

        Args:
            file_path: Path to the Excel file.
            sheet_name: Sheet name to read. Reads first sheet if None.
            has_headers: Whether the first row contains headers.
            start_row: Starting row (1-indexed).
            end_row: Ending row (1-indexed, inclusive). None = all.

        Returns:
            SheetData with the sheet contents.
        """
        self._ensure_active()
        self._increment_call_count()

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = path.suffix.lower()

        if ext in (".xlsx", ".xls"):
            if self._has_openpyxl:
                return self._read_with_openpyxl(path, sheet_name, has_headers, start_row, end_row)
            if ext == ".xlsx":
                # R5-9：无 openpyxl 时走标准库最小 xlsx 读取器，绝不把 zip
                # 字节当 UTF-8 文本喂给 CSV 读取器。
                return self._read_xlsx_minimal(path, sheet_name, has_headers, start_row, end_row)
            raise PluginExecutionError(
                "读取 .xls 文件需要 openpyxl 后端（本环境未安装），"
                "无法读取旧版二进制 Excel 文件。"
            )
        elif ext == ".csv":
            return self._read_csv(path, has_headers, start_row, end_row)
        elif ext == ".tsv":
            return self._read_tsv(path, has_headers, start_row, end_row)
        else:
            # 未知扩展名：先嗅探内容。zip 容器（疑似 .xlsx）绝不进 CSV 回退；
            # 其余文本按 CSV 读（旧行为），openpyxl 在位时优先试它。
            if self._has_openpyxl:
                try:
                    return self._read_with_openpyxl(path, sheet_name, has_headers, start_row, end_row)
                except Exception:
                    pass
            with open(path, "rb") as fh:
                magic = fh.read(4)
            if magic[:2] == b"PK":
                raise PluginExecutionError(
                    "该文件是 zip 容器（疑似 .xlsx），请用 .xlsx 扩展名读取；"
                    "不要把 zip 字节当 CSV 文本读。"
                )
            return self._read_csv(path, has_headers, start_row, end_row)

    def write_excel(
        self,
        file_path: str,
        data: Union[List[List[Any]], Dict[str, List[List[Any]]]],
        sheet_name: str = "Sheet1",
        headers: Optional[List[str]] = None,
    ) -> bool:
        """Write data to an Excel file.

        Args:
            file_path: Output file path.
            data: Either a 2D list (single sheet) or dict of sheet_name -> 2D list.
            sheet_name: Default sheet name (for single sheet data).
            headers: Optional headers to prepend.

        Returns:
            True if write succeeded.
        """
        self._ensure_active()
        self._increment_call_count()

        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        ext = path.suffix.lower()

        # Normalize data to dict format
        if isinstance(data, list):
            sheets_data = {sheet_name: data}
        else:
            sheets_data = data

        try:
            if ext in (".xlsx", ".xls"):
                if not self._has_openpyxl:
                    # R5-9：无 openpyxl 时拒绝把 CSV 内容写进 .xlsx/.xls 文件
                    # （旧行为会产出一个扩展名与内容不符的坏文件），明示降级。
                    raise PluginExecutionError(
                        f"写入 {ext} 文件需要 openpyxl 后端（本环境未安装），"
                        "无法写入真正的 Excel 文件；请改写 .csv 或安装 openpyxl。"
                    )
                return self._write_with_openpyxl(path, sheets_data, headers)
            elif ext == ".csv":
                # For CSV, write first sheet only
                first_sheet = next(iter(sheets_data.values()))
                return self._write_csv(path, first_sheet, headers)
            elif ext == ".tsv":
                first_sheet = next(iter(sheets_data.values()))
                return self._write_tsv(path, first_sheet, headers)
            else:
                # Default to CSV
                first_sheet = next(iter(sheets_data.values()))
                return self._write_csv(path, first_sheet, headers)
        except Exception as e:
            self._set_error(f"Write failed: {e}")
            return False

    def list_sheets(self, file_path: str) -> List[str]:
        """List all sheet names in an Excel file.

        Args:
            file_path: Path to the Excel file.

        Returns:
            List of sheet names.
        """
        self._ensure_active()
        self._increment_call_count()

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = path.suffix.lower()

        if ext in (".xlsx", ".xls") and self._has_openpyxl:
            import openpyxl
            wb = openpyxl.load_workbook(path, read_only=True)
            sheets = wb.sheetnames
            wb.close()
            return sheets
        if ext == ".xlsx":
            # R5-9：无 openpyxl 时用标准库读工作簿结构列真实表名，
            # 不再谎报“只有一个以文件名为名的表”。
            try:
                check_xlsx_zip_declared_size(str(path))
                with zipfile.ZipFile(path) as zf:
                    return list(self._xlsx_sheet_map(zf).keys())
            except (zipfile.BadZipFile, OSError, ValueError,
                    ET.ParseError, XmlParseError) as exc:
                raise PluginExecutionError(
                    f"无法列出工作表：文件损坏或不是有效的 .xlsx 文件（{exc}）。"
                ) from exc
        if ext == ".xls" and not self._has_openpyxl:
            raise PluginExecutionError(
                "列出 .xls 工作表需要 openpyxl 后端（本环境未安装）。"
            )
        # CSV/TSV has only one "sheet"
        return [path.stem]

    def get_cell(
        self,
        file_path: str,
        cell_ref: str,
        sheet_name: Optional[str] = None,
    ) -> CellValue:
        """Get value of a specific cell.

        Args:
            file_path: Path to the Excel file.
            cell_ref: Cell reference (e.g., "A1", "B2").
            sheet_name: Sheet name.

        Returns:
            CellValue with the cell data.
        """
        self._ensure_active()
        self._increment_call_count()

        row, col = self._cell_ref_to_row_col(cell_ref)

        if self._has_openpyxl:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            ws = wb[sheet_name] if sheet_name else wb.active
            value = ws.cell(row=row, column=col).value
            wb.close()

            data_type = self._infer_data_type(value)
            return CellValue(
                value=value,
                row=row,
                column=col,
                cell_ref=cell_ref,
                data_type=data_type,
            )
        else:
            # CSV fallback
            data = self.read_excel(file_path)
            if row <= len(data.rows) and col <= data.column_count:
                value = data.rows[row - 1][col - 1]
                data_type = self._infer_data_type(value)
                return CellValue(
                    value=value,
                    row=row,
                    column=col,
                    cell_ref=cell_ref,
                    data_type=data_type,
                )
            else:
                return CellValue(
                    value=None,
                    row=row,
                    column=col,
                    cell_ref=cell_ref,
                    data_type="empty",
                )

    def get_info(self, file_path: str) -> ExcelInfo:
        """Get information about an Excel file.

        Args:
            file_path: Path to the Excel file.

        Returns:
            ExcelInfo with file metadata.
        """
        self._ensure_active()
        self._increment_call_count()

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_size = path.stat().st_size
        sheet_names = self.list_sheets(file_path)

        total_rows = 0
        total_cells = 0

        for sheet in sheet_names:
            try:
                data = self.read_excel(file_path, sheet_name=sheet)
                total_rows += data.row_count
                total_cells += data.row_count * data.column_count
            except Exception:
                pass

        return ExcelInfo(
            file_path=str(path),
            file_size=file_size,
            sheet_count=len(sheet_names),
            sheet_names=sheet_names,
            total_rows=total_rows,
            total_cells=total_cells,
        )

    def validate_data(
        self,
        file_path: str,
        sheet_name: Optional[str] = None,
        rules: Optional[Dict[str, Any]] = None,
    ) -> ValidationResult:
        """Validate data in an Excel sheet.

        Args:
            file_path: Path to the Excel file.
            sheet_name: Sheet to validate.
            rules: Validation rules dict with keys:
                - required_columns: list of required column names
                - unique_columns: columns that must be unique
                - type_rules: {column: type} type validation
                - range_rules: {column: {min, max}} numeric range

        Returns:
            ValidationResult with errors and warnings.
        """
        self._ensure_active()
        self._increment_call_count()

        data = self.read_excel(file_path, sheet_name=sheet_name, has_headers=True)
        errors: List[Dict[str, Any]] = []
        warnings: List[Dict[str, Any]] = []
        valid_cells = 0
        total_cells = 0

        rules = rules or {}

        # Check required columns
        required_cols = rules.get("required_columns", [])
        for col_name in required_cols:
            if col_name not in data.headers:
                errors.append({
                    "type": "missing_column",
                    "column": col_name,
                    "message": f"Required column '{col_name}' is missing",
                })

        # Check unique columns
        unique_cols = rules.get("unique_columns", [])
        for col_name in unique_cols:
            if col_name in data.headers:
                col_idx = data.headers.index(col_name)
                values = [row[col_idx] for row in data.rows if col_idx < len(row)]
                seen = set()
                for i, val in enumerate(values):
                    if val in seen and val is not None and val != "":
                        errors.append({
                            "type": "duplicate_value",
                            "row": i + 2,  # +2 because row 1 is header, 1-indexed
                            "column": col_name,
                            "value": val,
                            "message": f"Duplicate value '{val}' in column '{col_name}'",
                        })
                    seen.add(val)

        # Check type rules
        type_rules = rules.get("type_rules", {})
        for col_name, expected_type in type_rules.items():
            if col_name in data.headers:
                col_idx = data.headers.index(col_name)
                for i, row in enumerate(data.rows):
                    if col_idx < len(row):
                        val = row[col_idx]
                        total_cells += 1
                        if val is None or val == "":
                            valid_cells += 1
                            continue
                        if not self._check_type(val, expected_type):
                            errors.append({
                                "type": "type_mismatch",
                                "row": i + 2,
                                "column": col_name,
                                "value": val,
                                "expected_type": expected_type,
                                "message": f"Value '{val}' is not of type {expected_type}",
                            })
                        else:
                            valid_cells += 1

        # Check range rules
        range_rules = rules.get("range_rules", {})
        for col_name, range_def in range_rules.items():
            if col_name in data.headers:
                col_idx = data.headers.index(col_name)
                for i, row in enumerate(data.rows):
                    if col_idx < len(row):
                        val = row[col_idx]
                        if val is None or val == "":
                            continue
                        try:
                            num_val = float(val)
                            if "min" in range_def and num_val < range_def["min"]:
                                errors.append({
                                    "type": "out_of_range",
                                    "row": i + 2,
                                    "column": col_name,
                                    "value": val,
                                    "message": f"Value {val} is below minimum {range_def['min']}",
                                })
                            if "max" in range_def and num_val > range_def["max"]:
                                errors.append({
                                    "type": "out_of_range",
                                    "row": i + 2,
                                    "column": col_name,
                                    "value": val,
                                    "message": f"Value {val} is above maximum {range_def['max']}",
                                })
                        except (ValueError, TypeError):
                            pass

        # Check for empty rows
        for i, row in enumerate(data.rows):
            if all(v is None or v == "" for v in row):
                warnings.append({
                    "type": "empty_row",
                    "row": i + 2,
                    "message": f"Row {i + 2} is empty",
                })

        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            valid_cells=valid_cells,
            total_cells=total_cells,
        )

    def evaluate_formula(self, formula: str, data: Optional[Dict[str, Any]] = None) -> Any:
        """Evaluate a basic Excel formula.

        Supports basic functions: SUM, AVERAGE, MIN, MAX, COUNT, IF, CONCATENATE
        and simple arithmetic.

        Args:
            formula: Formula string (e.g., "=SUM(A1:A5)").
            data: Optional dict of cell values for reference.

        Returns:
            Evaluated result.
        """
        self._ensure_active()
        self._increment_call_count()

        if not formula:
            return None

        # Remove leading =
        expr = formula.lstrip("=").strip()

        data = data or {}

        try:
            # Handle SUM function
            sum_match = re.match(r'SUM\((.+)\)', expr, re.I)
            if sum_match:
                range_str = sum_match.group(1)
                values = self._resolve_range(range_str, data)
                return sum(v for v in values if isinstance(v, (int, float)))

            # Handle AVERAGE
            avg_match = re.match(r'AVERAGE\((.+)\)', expr, re.I)
            if avg_match:
                range_str = avg_match.group(1)
                values = [v for v in self._resolve_range(range_str, data)
                         if isinstance(v, (int, float))]
                return sum(values) / len(values) if values else 0

            # Handle MIN
            min_match = re.match(r'MIN\((.+)\)', expr, re.I)
            if min_match:
                range_str = min_match.group(1)
                values = [v for v in self._resolve_range(range_str, data)
                         if isinstance(v, (int, float))]
                return min(values) if values else 0

            # Handle MAX
            max_match = re.match(r'MAX\((.+)\)', expr, re.I)
            if max_match:
                range_str = max_match.group(1)
                values = [v for v in self._resolve_range(range_str, data)
                         if isinstance(v, (int, float))]
                return max(values) if values else 0

            # Handle COUNT
            count_match = re.match(r'COUNT\((.+)\)', expr, re.I)
            if count_match:
                range_str = count_match.group(1)
                values = [v for v in self._resolve_range(range_str, data)
                         if isinstance(v, (int, float))]
                return len(values)

            # Handle IF
            if_match = re.match(r'IF\((.+),(.+),(.+)\)', expr, re.I)
            if if_match:
                condition = if_match.group(1).strip()
                true_val = if_match.group(2).strip()
                false_val = if_match.group(3).strip()
                # Simple condition evaluation
                if self._eval_condition(condition, data):
                    return self._parse_value(true_val)
                else:
                    return self._parse_value(false_val)

            # Simple arithmetic: delegate to the sole safe-math authority
            # (simpleeval); a raw eval() here executed arbitrary code from
            # a formula string, and Bandit only scans src/, not plugins/.
            try:
                from src.common.safe_math import evaluate_math_expression

                names = {
                    str(ref).upper(): val
                    for ref, val in data.items()
                    if isinstance(val, (int, float))
                    and not isinstance(val, bool)
                }
                return evaluate_math_expression(
                    expr.replace("^", "**").upper(),
                    names=names,
                    allow_complex=False,
                )
            except Exception:
                return f"#ERROR: {formula}"

        except Exception as e:
            return f"#ERROR: {e}"

    # ==================== Internal Helpers ====================

    # ==================== Minimal stdlib .xlsx reader (R5-9) ====================
    # openpyxl 未安装时的内置读取器：只用 zipfile + XML。覆盖数值/字符串/
    # 共享字符串/日期样式；合并单元格、公式重算、图表等不在覆盖范围。
    # 装上 openpyxl 后自动走完整路径，本节只在无后端时启用。

    @staticmethod
    def _xml_local(tag: str) -> str:
        return tag.rsplit("}", 1)[-1] if "}" in tag else tag

    @staticmethod
    def _cell_ref_to_col(ref: str) -> int:
        letters = "".join(ch for ch in ref if ch.isalpha()).upper()
        col = 0
        for ch in letters:
            col = col * 26 + (ord(ch) - ord("A") + 1)
        return col

    def _xlsx_sheet_map(self, zf: zipfile.ZipFile) -> Dict[str, str]:
        """工作表名 -> 包内 sheet XML 路径（按 workbook.xml + rels 解析）。"""
        try:
            wb_root = parse_xml(zf.read("xl/workbook.xml"))
        except KeyError as exc:
            raise XmlParseError("workbook.xml 缺失") from exc
        rels: Dict[str, str] = {}
        try:
            rels_root = parse_xml(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rels_root:
                rid = rel.get("Id")
                target = rel.get("Target") or ""
                if rid:
                    rels[rid] = target
        except KeyError:
            pass
        out: Dict[str, str] = {}
        for sheets in wb_root:
            if self._xml_local(sheets.tag) != "sheets":
                continue
            for sheet in sheets:
                name = sheet.get("name") or ""
                rid = sheet.get(
                    "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
                )
                target = rels.get(rid or "", "")
                if not name:
                    continue
                if target.startswith("/"):
                    out[name] = target.lstrip("/")
                elif target:
                    out[name] = "xl/" + target
                else:
                    out[name] = (
                        f"xl/worksheets/sheet{sheet.get('sheetId') or '1'}.xml"
                    )
        return out

    def _xlsx_shared_strings(self, zf: zipfile.ZipFile) -> List[str]:
        try:
            raw = zf.read("xl/sharedStrings.xml")
        except KeyError:
            return []
        root = parse_xml(raw)
        out: List[str] = []
        for si in root:
            if self._xml_local(si.tag) != "si":
                continue
            parts = [
                node.text
                for node in si.iter()
                if self._xml_local(node.tag) == "t" and node.text
            ]
            out.append("".join(parts))
        return out

    _XLSX_BUILTIN_DATE_FMT_IDS = set(range(14, 23)) | set(range(27, 37)) | {45, 46, 47}

    def _xlsx_date_styles(self, zf: zipfile.ZipFile) -> Dict[int, bool]:
        """cellXfs 下标 -> 该样式是否为日期/时间格式。"""
        try:
            root = parse_xml(zf.read("xl/styles.xml"))
        except (KeyError, XmlParseError):
            return {}
        custom: Dict[int, str] = {}
        xfs: List[int] = []
        for child in root:
            local = self._xml_local(child.tag)
            if local == "numFmts":
                for fmt in child:
                    try:
                        custom[int(fmt.get("numFmtId"))] = fmt.get("formatCode") or ""
                    except (TypeError, ValueError):
                        pass
            elif local == "cellXfs":
                for xf in child:
                    try:
                        xfs.append(int(xf.get("numFmtId") or 0))
                    except ValueError:
                        xfs.append(0)
        out: Dict[int, bool] = {}
        for idx, fmt_id in enumerate(xfs):
            if fmt_id in self._XLSX_BUILTIN_DATE_FMT_IDS:
                out[idx] = True
                continue
            code = custom.get(fmt_id, "")
            out[idx] = bool(code) and bool(
                re.search(r"y{2,4}|d{1,2}|h{1,2}:m", code)
            )
        return out

    @staticmethod
    def _xlsx_number(
        raw: Optional[str], style_idx: Optional[str], date_styles: Dict[int, bool]
    ) -> Any:
        if raw is None or raw == "":
            return None
        try:
            num = float(raw)
        except ValueError:
            return raw
        if style_idx is not None:
            try:
                if date_styles.get(int(style_idx)):
                    dt = datetime(1899, 12, 30) + timedelta(days=num)
                    if num % 1 == 0:
                        return dt.strftime("%Y-%m-%d")
                    return dt.strftime("%Y-%m-%d %H:%M:%S")
            except (ValueError, OverflowError):
                pass
        if num == int(num):
            return int(num)
        return num

    def _xlsx_parse_sheet(
        self,
        zf: zipfile.ZipFile,
        sheet_file: str,
        shared: List[str],
        date_styles: Dict[int, bool],
    ) -> List[List[Any]]:
        """解析一个 sheet 的 XML，返回稠密行表（空单元格补 None）。"""
        root = parse_xml(zf.read(sheet_file))
        cells: Dict[Tuple[int, int], Any] = {}
        row_seq = 0
        for node in root.iter():
            if self._xml_local(node.tag) != "row":
                continue
            row_seq += 1
            try:
                row_idx = int(node.get("r") or row_seq)
            except ValueError:
                row_idx = row_seq
            col_seq = 0
            for cell in node:
                if self._xml_local(cell.tag) != "c":
                    continue
                ref = cell.get("r") or ""
                if ref:
                    col = self._cell_ref_to_col(ref)
                    digits = "".join(ch for ch in ref if ch.isdigit())
                    if digits:
                        try:
                            row_idx = int(digits)
                        except ValueError:
                            pass
                else:
                    col_seq += 1
                    col = col_seq
                ctype = cell.get("t") or ""
                style_idx = cell.get("s")
                value_node = None
                is_node = None
                for sub in cell:
                    local = self._xml_local(sub.tag)
                    if local == "v":
                        value_node = sub
                    elif local == "is":
                        is_node = sub
                raw = value_node.text if value_node is not None else None
                if ctype == "s":
                    try:
                        value: Any = shared[int(raw)] if raw is not None else None
                    except (ValueError, IndexError):
                        value = None
                elif ctype == "inlineStr":
                    value = (
                        "".join(
                            t.text or ""
                            for t in is_node.iter()
                            if self._xml_local(t.tag) == "t"
                        )
                        if is_node is not None
                        else None
                    )
                elif ctype == "b":
                    value = raw == "1"
                elif ctype in ("e", "str"):
                    value = raw
                else:
                    value = self._xlsx_number(raw, style_idx, date_styles)
                cells[(row_idx, col)] = value
        if not cells:
            return []
        max_row = max(r for r, _ in cells)
        max_col = max(c for _, c in cells)
        return [
            [cells.get((r, c)) for c in range(1, max_col + 1)]
            for r in range(1, max_row + 1)
        ]

    def _read_xlsx_minimal(
        self,
        path: Path,
        sheet_name: Optional[str],
        has_headers: bool,
        start_row: int,
        end_row: Optional[int],
    ) -> SheetData:
        """用标准库读 .xlsx（无 openpyxl 时的内置路径）。

        损坏文件不抛错：返回带 ``warnings`` 的空结果并写明“已降级”，
        调用方凭 warnings 区分“文件损坏”与“文件本身是空表”。
        缺失工作表同样返回带 warnings 的空结果（不抛错）。
        """
        def _degraded(note: str) -> SheetData:
            return SheetData(
                name=sheet_name or "", rows=[], headers=[],
                row_count=0, column_count=0, warnings=[note],
            )

        try:
            check_xlsx_zip_declared_size(str(path))
            zf = zipfile.ZipFile(path)
        except ValueError as exc:
            return _degraded(f"文件损坏：{exc}已降级返回空结果。")
        except zipfile.BadZipFile as exc:
            return _degraded(f"文件损坏：无法作为 zip 打开（{exc}），已降级返回空结果。")
        except OSError as exc:
            return _degraded(f"文件损坏：无法读取文件（{exc}），已降级返回空结果。")
        with zf:
            try:
                sheet_map = self._xlsx_sheet_map(zf)
            except XmlParseError as exc:
                return _degraded(f"文件损坏：工作簿结构无法解析（{exc}），已降级返回空结果。")
            if not sheet_map:
                return _degraded("文件损坏：工作簿中没有任何工作表，已降级返回空结果。")
            if sheet_name is None:
                target_name, target_file = next(iter(sheet_map.items()))
            elif sheet_name in sheet_map:
                target_name, target_file = sheet_name, sheet_map[sheet_name]
            else:
                return SheetData(
                    name=sheet_name, rows=[], headers=[],
                    row_count=0, column_count=0,
                    warnings=[
                        f"没有名为 '{sheet_name}' 的工作表。"
                        f"现有工作表：{', '.join(sheet_map)}。"
                    ],
                )
            try:
                shared = self._xlsx_shared_strings(zf)
                date_styles = self._xlsx_date_styles(zf)
                grid = self._xlsx_parse_sheet(zf, target_file, shared, date_styles)
            except (zipfile.BadZipFile, XmlParseError, KeyError) as exc:
                return _degraded(f"文件损坏：工作表内容无法解析（{exc}），已降级返回空结果。")
        start = max(1, start_row)
        end = min(len(grid), end_row or len(grid))
        sliced = grid[start - 1:end] if grid else []
        if has_headers and sliced:
            headers = [str(h) if h is not None else "" for h in sliced[0]]
            data_rows = sliced[1:]
        else:
            width0 = max((len(r) for r in sliced), default=0)
            headers = [f"Column_{i+1}" for i in range(width0)]
            data_rows = sliced
        width = max([len(headers)] + [len(r) for r in data_rows] + [0])
        headers = headers + [""] * (width - len(headers))
        data_rows = [list(r) + [None] * (width - len(r)) for r in data_rows]
        return SheetData(
            name=target_name, rows=data_rows, headers=headers,
            row_count=len(data_rows), column_count=width,
        )

    def _read_with_openpyxl(
        self,
        path: Path,
        sheet_name: Optional[str],
        has_headers: bool,
        start_row: int,
        end_row: Optional[int],
    ) -> SheetData:
        """Read Excel using openpyxl."""
        import openpyxl

        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb[sheet_name] if sheet_name else wb.active

        rows: List[List[Any]] = []
        headers: List[str] = []

        start = max(1, start_row)
        max_row = ws.max_row
        end = min(max_row, end_row or max_row)

        for row_idx in range(start, end + 1):
            row_data = []
            for col_idx in range(1, ws.max_column + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                row_data.append(cell.value)
            rows.append(row_data)

        if has_headers and rows:
            headers = [str(h) if h is not None else "" for h in rows[0]]
            rows = rows[1:]
        else:
            headers = [f"Column_{i+1}" for i in range(ws.max_column)]

        wb.close()

        return SheetData(
            name=ws.title,
            rows=rows,
            headers=headers,
            row_count=len(rows),
            column_count=len(headers),
        )

    def _read_csv(
        self, path: Path, has_headers: bool, start_row: int, end_row: Optional[int]
    ) -> SheetData:
        """Read CSV file."""
        rows: List[List[str]] = []
        headers: List[str] = []

        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            all_rows = list(reader)

        start = max(0, start_row - 1)
        end = len(all_rows) if end_row is None else min(len(all_rows), end_row)

        slice_rows = all_rows[start:end]

        if has_headers and slice_rows:
            headers = slice_rows[0]
            rows = slice_rows[1:]
        else:
            rows = slice_rows
            headers = [f"Column_{i+1}" for i in range(len(rows[0]) if rows else 0)]

        return SheetData(
            name=path.stem,
            rows=rows,
            headers=headers,
            row_count=len(rows),
            column_count=len(headers),
        )

    def _read_tsv(
        self, path: Path, has_headers: bool, start_row: int, end_row: Optional[int]
    ) -> SheetData:
        """Read TSV file."""
        rows: List[List[str]] = []
        headers: List[str] = []

        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f, delimiter="\t")
            all_rows = list(reader)

        start = max(0, start_row - 1)
        end = len(all_rows) if end_row is None else min(len(all_rows), end_row)
        slice_rows = all_rows[start:end]

        if has_headers and slice_rows:
            headers = slice_rows[0]
            rows = slice_rows[1:]
        else:
            rows = slice_rows
            headers = [f"Column_{i+1}" for i in range(len(rows[0]) if rows else 0)]

        return SheetData(
            name=path.stem,
            rows=rows,
            headers=headers,
            row_count=len(rows),
            column_count=len(headers),
        )

    def _write_with_openpyxl(
        self,
        path: Path,
        sheets_data: Dict[str, List[List[Any]]],
        headers: Optional[List[str]],
    ) -> bool:
        """Write Excel using openpyxl."""
        import openpyxl

        wb = openpyxl.Workbook()
        first = True

        for sheet_name, data_rows in sheets_data.items():
            if first:
                ws = wb.active
                ws.title = sheet_name
                first = False
            else:
                ws = wb.create_sheet(title=sheet_name)

            start_row = 1
            if headers:
                for col_idx, header in enumerate(headers, 1):
                    ws.cell(row=1, column=col_idx, value=header)
                start_row = 2

            for row_idx, row_data in enumerate(data_rows, start_row):
                for col_idx, value in enumerate(row_data, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)

        wb.save(path)
        return True

    def _write_csv(
        self, path: Path, data: List[List[Any]], headers: Optional[List[str]]
    ) -> bool:
        """Write CSV file."""
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if headers:
                writer.writerow(headers)
            writer.writerows(data)
        return True

    def _write_tsv(
        self, path: Path, data: List[List[Any]], headers: Optional[List[str]]
    ) -> bool:
        """Write TSV file."""
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, delimiter="\t")
            if headers:
                writer.writerow(headers)
            writer.writerows(data)
        return True

    def _cell_ref_to_row_col(self, cell_ref: str) -> Tuple[int, int]:
        """Convert cell reference (e.g., 'A1') to (row, column) 1-indexed."""
        match = re.match(r'([A-Za-z]+)(\d+)', cell_ref)
        if not match:
            raise ValueError(f"Invalid cell reference: {cell_ref}")

        col_str = match.group(1).upper()
        row = int(match.group(2))

        # Convert column letters to number
        col = 0
        for c in col_str:
            col = col * 26 + (ord(c) - ord('A') + 1)

        return row, col

    def _infer_data_type(self, value: Any) -> str:
        """Infer the data type of a cell value."""
        if value is None or value == "":
            return "empty"
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, (int, float)):
            return "number"
        if isinstance(value, str):
            if value.startswith("="):
                return "formula"
            return "string"
        return "string"

    def _check_type(self, value: Any, expected_type: str) -> bool:
        """Check if a value matches the expected type."""
        expected_type = expected_type.lower()
        if value is None or value == "":
            return True  # Empty values pass (use required for non-empty)

        if expected_type in ("number", "int", "float", "numeric"):
            try:
                float(value)
                return True
            except (ValueError, TypeError):
                return False
        elif expected_type in ("string", "str", "text"):
            return isinstance(value, str) or True  # Most values are strings
        elif expected_type in ("boolean", "bool"):
            return isinstance(value, bool) or str(value).lower() in ("true", "false", "yes", "no")
        elif expected_type in ("date", "datetime"):
            # Simple date check
            date_patterns = [
                r'\d{4}-\d{2}-\d{2}',
                r'\d{2}/\d{2}/\d{4}',
                r'\d{2}-\d{2}-\d{4}',
            ]
            val_str = str(value)
            return any(re.match(p, val_str) for p in date_patterns)
        elif expected_type in ("email",):
            return bool(re.match(r'^[\w\.-]+@[\w\.-]+\.\w+$', str(value)))
        elif expected_type in ("url", "uri"):
            return bool(re.match(r'^https?://', str(value)))
        return True

    def _resolve_range(self, range_str: str, data: Dict[str, Any]) -> List[Any]:
        """Resolve a cell range like 'A1:A5' to list of values."""
        if ":" in range_str:
            start, end = range_str.split(":")
            start_row, start_col = self._cell_ref_to_row_col(start.strip())
            end_row, end_col = self._cell_ref_to_row_col(end.strip())
            values = []
            # For single column range
            if start_col == end_col:
                for r in range(start_row, end_row + 1):
                    col_letter = self._col_to_letter(start_col)
                    ref = f"{col_letter}{r}"
                    values.append(data.get(ref, 0))
            return values
        else:
            # Single cell
            return [data.get(range_str.upper(), 0)]

    def _col_to_letter(self, col: int) -> str:
        """Convert column number to letter."""
        result = ""
        while col > 0:
            col -= 1
            result = chr(ord('A') + col % 26) + result
            col //= 26
        return result

    def _eval_condition(self, condition: str, data: Dict[str, Any]) -> bool:
        """Evaluate a simple condition string."""
        # Handle >, <, =, >=, <=, !=
        condition = condition.strip()

        for op in [">=", "<=", "!=", "=", ">", "<"]:
            if op in condition:
                parts = condition.split(op, 1)
                if len(parts) == 2:
                    left = self._parse_value(parts[0].strip(), data)
                    right = self._parse_value(parts[1].strip(), data)

                    if op == ">":
                        return left > right
                    elif op == "<":
                        return left < right
                    elif op == ">=":
                        return left >= right
                    elif op == "<=":
                        return left <= right
                    elif op == "=":
                        return left == right
                    elif op == "!=":
                        return left != right
        return bool(condition)

    def _parse_value(self, val_str: str, data: Optional[Dict[str, Any]] = None) -> Any:
        """Parse a value string to appropriate type."""
        val_str = val_str.strip()

        # Check if it's a cell reference
        data = data or {}
        if val_str.upper() in data:
            return data[val_str.upper()]

        # Try number
        try:
            if "." in val_str:
                return float(val_str)
            return int(val_str)
        except ValueError:
            pass

        # Check boolean
        if val_str.lower() in ("true", "yes"):
            return True
        if val_str.lower() in ("false", "no"):
            return False

        # Remove quotes if present
        if (val_str.startswith('"') and val_str.endswith('"')) or \
           (val_str.startswith("'") and val_str.endswith("'")):
            return val_str[1:-1]

        return val_str
