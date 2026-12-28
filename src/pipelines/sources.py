"""
Data source stages for Jarvis AI OS pipelines.

Provides various data source implementations that can be used as the
entry point of a pipeline. Each source supports both batch and
incremental reading patterns.

Sources:
    - FileSource: Read from text, CSV, JSON, XML files
    - DatabaseSource: Read from SQL databases
    - APISource: Read from REST APIs
    - StreamSource: Streaming data interface
    - MemorySource: Read from in-memory data structures
"""

from __future__ import annotations

import csv
import io
import logging
import os
from abc import abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Optional

from src.common.dot_path import MISSING, resolve_dot_path
from src.common.http_client import http_request
from src.common.xml_parse import XmlParseError, parse_xml

from src.common.pipeline_value import (
    pipeline_batch_size_or_none, pipeline_enum_or_none,
    pipeline_mapping_or_none, pipeline_path_or_none,
    pipeline_record_or_value, pipeline_text_or_none, pipeline_timeout_or_none,
    source_headers_or_none, source_json_loads, source_params_or_none,
    source_record_copy, source_url_or_none)

from .base import (PipelineContext, PipelineError, PipelineStage,
                   validate_text_encoding)

logger = logging.getLogger(__name__)


def _judged_size(size: Any, stage_name: str) -> int:
    judged = pipeline_batch_size_or_none(size)
    if judged is None:
        raise PipelineError(
            "batch size must be a positive integer",
            stage_name=stage_name)
    return judged


def _judged_pagination(value: Any, stage_name: str) -> Dict[str, Any]:
    """Re-judged pagination config; tampered shapes fail closed.

    Init judged the counts, but a tampered dict bare-crashed
    ``_has_more_pages``/fetch comparisons (source-check-d).
    """
    judged = pipeline_mapping_or_none(value)
    if judged is None:
        raise PipelineError(
            "pagination must be a mapping", stage_name=stage_name)
    for key in ("max_pages", "per_page"):
        if key in judged and pipeline_batch_size_or_none(
                judged[key]) is None:
            raise PipelineError(
                "pagination counts must be positive integers",
                stage_name=stage_name)
    if "timeout" in judged and pipeline_timeout_or_none(
            judged["timeout"]) is None:
        raise PipelineError(
            "pagination timeout is invalid", stage_name=stage_name)
    for key in ("page_param", "per_page_param"):
        if key in judged and pipeline_text_or_none(
                judged[key], 128) is None:
            raise PipelineError(
                "pagination param names must be text",
                stage_name=stage_name)
    return judged


@dataclass
class SourceStats:
    """Statistics for a data source read operation.

    Attributes:
        records_read: Total number of records read.
        bytes_read: Total bytes read (if applicable).
        errors: Number of read errors encountered.
        skipped: Number of records skipped.
    """

    records_read: int = 0
    bytes_read: int = 0
    errors: int = 0
    skipped: int = 0


class BaseSource(PipelineStage[None, List[Dict[str, Any]]]):
    """Abstract base class for all data sources.

    Data sources are pipeline stages that produce data from an external
    source. They ignore their input (which is typically None or initial
    context) and output a list of records (dicts).

    Subclasses must implement: read(), read_batch(), has_more(), close().
    """

    def __init__(
        self,
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name, description=description)
        judged_batch = pipeline_batch_size_or_none(batch_size)
        if judged_batch is None:
            raise PipelineError(
                "batch_size must be a positive integer",
                stage_name=self.name)
        self.batch_size = judged_batch
        self._stats = SourceStats()
        self._closed = True  # Start closed; open() sets to False
        self._opened = False  # Whether open() has been called at least once
        self._buffer: List[Dict[str, Any]] = []

    def process(self, data: Any, context: PipelineContext) -> List[Dict[str, Any]]:
        """Read all data from the source.

        Args:
            data: Input data (ignored for sources).
            context: Pipeline context.

        Returns:
            List of records read from the source.
        """
        self._stats = SourceStats()
        self._buffer.clear()
        result: List[Dict[str, Any]] = []
        batch_size = _judged_size(self.batch_size, self.name)

        try:
            self.open(context)
            while self.has_more():
                batch = self.read_batch(batch_size, context)
                if not batch:
                    break
                result.extend(batch)
        finally:
            self.close()

        context.set_variable(f"{self.name}_stats", self._stats)
        return result

    @abstractmethod
    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open the source for reading.

        Args:
            context: Optional pipeline context.
        """
        ...

    @abstractmethod
    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all available data at once.

        Args:
            context: Optional pipeline context.

        Returns:
            List of records.
        """
        ...

    @abstractmethod
    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of records.

        Args:
            size: Maximum number of records to read.
            context: Optional pipeline context.

        Returns:
            List of up to `size` records.
        """
        ...

    @abstractmethod
    def has_more(self) -> bool:
        """Check if there is more data to read.

        Returns:
            True if more data is available.
        """
        ...

    @abstractmethod
    def close(self) -> None:
        """Close the source and release resources."""
        ...

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """Iterate over records one at a time.

        Yields:
            Individual records from the source.
        """
        try:
            self.open()
            while self.has_more():
                batch = self.read_batch(_judged_size(self.batch_size, self.name))
                for record in batch:
                    yield record
        finally:
            self.close()


class FileSource(BaseSource):
    """Read data from files in various formats.

    Supported formats: txt (line-based), csv, json, jsonl, xml.

    Attributes:
        file_path: Path to the source file.
        file_format: Format of the file ('auto', 'txt', 'csv', 'json', 'jsonl', 'xml').
        encoding: File encoding.
        csv_delimiter: Delimiter character for CSV files.
        json_path: JSONPath-like selector for nested JSON data.
    """

    SUPPORTED_FORMATS = {"auto", "txt", "csv", "json", "jsonl", "xml"}

    def __init__(
        self,
        file_path: str,
        file_format: str = "auto",
        encoding: str = "utf-8",
        csv_delimiter: str = ",",
        csv_has_header: bool = True,
        json_path: Optional[str] = None,
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        judged_path = pipeline_path_or_none(file_path)
        if judged_path is None:
            raise PipelineError("file_path must be a path",
                                stage_name="FileSource")
        judged_format = pipeline_enum_or_none(
            file_format, FileSource.SUPPORTED_FORMATS)
        if judged_format is None:
            raise PipelineError("Unsupported file format",
                                stage_name="FileSource")
        super().__init__(name=name or "FileSource",
                         batch_size=batch_size, description=description)
        self.file_path = judged_path
        self.file_format = judged_format
        self.encoding = validate_text_encoding(encoding, self.name)
        from src.common.csv_value import csv_delimiter_or_none
        delimiter = csv_delimiter_or_none(csv_delimiter)
        if delimiter is None:
            raise PipelineError(
                "csv_delimiter 须为单字符分隔符",
                stage_name=self.name)
        self.csv_delimiter = delimiter
        if not isinstance(csv_has_header, bool):
            raise PipelineError(
                "csv_has_header 须为布尔值", stage_name=self.name)
        self.csv_has_header = csv_has_header
        judged_json_path = (pipeline_text_or_none(json_path, 512)
                            if json_path is not None else None)
        if json_path is not None and judged_json_path is None:
            raise PipelineError("json_path must be text",
                                stage_name=self.name)
        self.json_path = judged_json_path
        self._file: Optional[io.TextIOBase] = None
        self._reader: Optional[Iterator[Dict[str, Any]]] = None
        self._line_num = 0

    def _detect_format(self) -> str:
        """Detect file format from extension."""
        if self.file_format != "auto":
            if self.file_format not in self.SUPPORTED_FORMATS:
                raise PipelineError(
                    "Unsupported file format", stage_name=self.name)
            return self.file_format

        ext = os.path.splitext(self.file_path)[1].lower().lstrip(".")
        fmt_map = {
            "txt": "txt",
            "csv": "csv",
            "json": "json",
            "jsonl": "jsonl",
            "ndjson": "jsonl",
            "xml": "xml",
        }
        detected = fmt_map.get(ext)
        if detected is None:
            raise PipelineError(
                "Cannot detect format from extension; "
                "specify file_format explicitly",
                stage_name=self.name)
        return detected

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open the file for reading."""
        self.close()
        self._line_num = 0
        self._stats = SourceStats()
        judged_path = pipeline_path_or_none(self.file_path)
        judged_format = pipeline_enum_or_none(
            self.file_format, FileSource.SUPPORTED_FORMATS)
        if judged_path is None or judged_format is None:
            raise PipelineError("file source is invalid",
                                stage_name=self.name)
        self.file_path = judged_path
        self.file_format = judged_format
        self.encoding = validate_text_encoding(self.encoding, self.name)
        # Tampered config re-judged at open, never bare crashes
        # from csv/json_path internals (source-check-d).
        from src.common.csv_value import csv_delimiter_or_none
        delimiter = csv_delimiter_or_none(self.csv_delimiter)
        if delimiter is None or type(self.csv_has_header) is not bool:
            raise PipelineError(
                "file source config is invalid", stage_name=self.name)
        self.csv_delimiter = delimiter
        if self.json_path is not None:
            judged_json_path = pipeline_text_or_none(
                self.json_path, 512)
            if judged_json_path is None:
                raise PipelineError(
                    "json_path must be text", stage_name=self.name)
            self.json_path = judged_json_path
        fmt = self._detect_format()
        self._closed = False
        if not os.path.isfile(self.file_path):
            raise PipelineError("File not found", stage_name=self.name)

        # utf-8-sig on read: a BOM must not pollute the first CSV
        # header / JSON token; identical to utf-8 when absent.
        # newline="" is the csv module contract (quoted embedded
        # newlines survive untranslated).
        read_encoding = ("utf-8-sig" if self.encoding.lower()
                         in ("utf-8", "utf8") else self.encoding)
        try:
            self._file = open(self.file_path, mode="r",
                              encoding=read_encoding, newline="")
        except OSError as e:
            raise PipelineError(
                "File cannot be opened", stage_name=self.name,
                original_error=e) from e

        if fmt == "txt":
            self._reader = self._read_txt()
        elif fmt == "csv":
            self._reader = self._read_csv()
        elif fmt == "json":
            self._reader = self._read_json()
        elif fmt == "jsonl":
            self._reader = self._read_jsonl()
        elif fmt == "xml":
            self._reader = self._read_xml()

    def _read_txt(self) -> Iterator[Dict[str, Any]]:
        """Read text file line by line."""
        assert self._file is not None
        try:
            for line in self._file:
                self._line_num += 1
                if len(line) > 1_000_000:
                    raise PipelineError(
                        "text line too large", stage_name=self.name)
                line = line.rstrip("\n\r")
                if line:
                    self._stats.records_read += 1
                    yield {"_line": self._line_num, "content": line}
        except UnicodeDecodeError as e:
            raise PipelineError(
                "file is not valid text", stage_name=self.name,
                original_error=e) from e

    def _read_csv(self) -> Iterator[Dict[str, Any]]:
        """Read CSV file row by row."""
        assert self._file is not None
        reader = csv.reader(self._file, delimiter=self.csv_delimiter)
        try:
            yield from self._csv_rows(reader)
        except (csv.Error, UnicodeDecodeError) as e:
            # Giant fields / bad encoding bare-crashed _csv.Error
            # (source-check-d); neutral PipelineError only.
            raise PipelineError(
                "csv file is invalid", stage_name=self.name,
                original_error=e) from e

    def _csv_rows(self, reader: Any) -> Iterator[Dict[str, Any]]:
        from src.common.csv_value import csv_header_names, csv_row_dict
        names: Optional[List[str]] = None
        for cells in reader:
            if not cells:
                continue
            self._line_num += 1
            if names is None:
                if self.csv_has_header:
                    names = csv_header_names(cells)
                    continue
                names = csv_header_names(
                    [""] * len(cells))
            self._stats.records_read += 1
            yield csv_row_dict(names, cells)

    def _read_json(self) -> Iterator[Dict[str, Any]]:
        """Read JSON file. Expects a list of objects or a single object."""
        assert self._file is not None
        content = self._file.read(16 * 1024 * 1024 + 1)
        if len(content) > 16 * 1024 * 1024:
            raise PipelineError("JSON file too large",
                                stage_name=self.name)
        self._stats.bytes_read = len(content.encode(self.encoding))

        try:
            data = source_json_loads(content)
        except ValueError as e:
            raise PipelineError(
                "Invalid JSON", stage_name=self.name,
                original_error=e) from e

        records = self._extract_json_data(data)
        for record in records:
            self._stats.records_read += 1
            yield pipeline_record_or_value(record)

    def _extract_json_data(self, data: Any) -> List[Any]:
        """Extract records from JSON data based on json_path."""
        if self.json_path:
            # 点号路径选择器（如 "data.items"）：遍历唯一权威
            # src.common.dot_path（jsonpointer），dict-only 契约不变。
            current = resolve_dot_path(data, self.json_path)
            if current is MISSING:
                return []
            return current if isinstance(current, list) else [current]

        if isinstance(data, list):
            return data
        return [data]

    def _read_jsonl(self) -> Iterator[Dict[str, Any]]:
        """Read JSON Lines file (one JSON object per line)."""
        assert self._file is not None
        for line in self._file:
            self._line_num += 1
            if len(line) > 1_000_000:
                raise PipelineError(
                    "jsonl line too large", stage_name=self.name)
            line = line.strip()
            if not line:
                continue
            try:
                record = source_json_loads(line)
                self._stats.records_read += 1
                yield pipeline_record_or_value(record)
            except ValueError as e:
                self._stats.errors += 1
                logger.warning(
                    "Invalid JSON on line %s: %s",
                    self._line_num, type(e).__name__)

    def _read_xml(self) -> Iterator[Dict[str, Any]]:
        """Read XML file, converting child elements to dict records."""
        assert self._file is not None
        content = self._file.read(16 * 1024 * 1024 + 1)
        if len(content) > 16 * 1024 * 1024:
            raise PipelineError("XML file too large",
                                stage_name=self.name)
        self._stats.bytes_read = len(content.encode(self.encoding))

        try:
            root = parse_xml(content)
        except XmlParseError as e:
            raise PipelineError(
                "Invalid XML", stage_name=self.name,
                original_error=e) from e

        # Treat each direct child of root as a record
        for child in root:
            record = self._xml_element_to_dict(child)
            self._stats.records_read += 1
            yield record

    def _xml_element_to_dict(self, element: Any) -> Dict[str, Any]:
        """Convert an XML element to a dictionary."""
        result: Dict[str, Any] = {}
        result.update(element.attrib)

        children = list(element)
        if children:
            for child in children:
                child_data = self._xml_element_to_dict(child)
                if child.tag in result:
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(child_data)
                else:
                    result[child.tag] = child_data
        elif element.text and element.text.strip():
            result["_text"] = element.text.strip()

        result["_tag"] = element.tag
        return result

    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all records from the file."""
        result: List[Dict[str, Any]] = []
        if not self._file:
            self.open(context)
        assert self._reader is not None
        if self._buffer:
            result.extend(self._buffer)
            self._buffer.clear()
        for record in self._reader:
            result.append(record)
        return result

    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of records from the file."""
        size = _judged_size(size, self.name)
        if not self._file:
            self.open(context)
        assert self._reader is not None
        batch: List[Dict[str, Any]] = []
        while self._buffer and len(batch) < size:
            batch.append(self._buffer.pop(0))
        try:
            for _ in range(size - len(batch)):
                batch.append(next(self._reader))
        except StopIteration:
            pass
        return batch

    def has_more(self) -> bool:
        """Check if there are more records to read."""
        if not self._file or self._closed:
            return False
        if self._buffer:
            return True
        if self._reader is None:
            return False
        try:
            self._buffer.append(next(self._reader))
            return True
        except StopIteration:
            return False

    def close(self) -> None:
        """Close the file."""
        if self._file and not self._file.closed:
            self._file.close()
        self._file = None
        self._reader = None
        self._closed = True


class DatabaseSource(BaseSource):
    """Read data from a SQL database.

    Provides a generic SQL-based data source interface.
    Actual database connection details are provided via a connection
    function or connection string.

    Attributes:
        query: SQL query to execute.
        connection_factory: Callable that returns a DB connection.
        params: Optional query parameters.
    """

    def __init__(
        self,
        query: str,
        connection_factory: Optional[Any] = None,
        connection_string: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "DatabaseSource",
                         batch_size=batch_size, description=description)
        judged_query = pipeline_text_or_none(query, 65536)
        if judged_query is None:
            raise PipelineError("query must be text", stage_name=self.name)
        if connection_factory is not None and not callable(
                connection_factory):
            raise PipelineError(
                "connection_factory must be callable",
                stage_name=self.name)
        # sqlite is the only driver: a path or :memory:, never a
        # URI with mode/secret query riding (source-check-d).
        judged_connection = (
            connection_string if connection_string == ":memory:"
            else pipeline_path_or_none(connection_string)
            if connection_string is not None else None)
        if connection_string is not None \
                and judged_connection is None:
            raise PipelineError(
                "connection_string must be a path",
                stage_name=self.name)
        judged_params = source_params_or_none(params)
        if judged_params is None:
            raise PipelineError("params must be a mapping",
                                stage_name=self.name)
        self.query = judged_query
        self.connection_factory = connection_factory
        self.connection_string = judged_connection
        self.params = judged_params
        self._connection = None
        self._cursor = None
        self._result_iter: Optional[Iterator[Dict[str, Any]]] = None

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open the database connection and execute the query."""
        self._stats = SourceStats()
        self._closed = False

        if self.connection_factory:
            if not callable(self.connection_factory):
                raise PipelineError(
                    "connection_factory must be callable",
                    stage_name=self.name)
            try:
                self._connection = self.connection_factory()
            except Exception as e:
                raise PipelineError(
                    f"Database connection failed: {type(e).__name__}",
                    stage_name=self.name, original_error=e) from e
        elif self.connection_string:
            # Lazy import to avoid hard dependency
            try:
                import sqlite3
                self._connection = sqlite3.connect(self.connection_string)
                self._connection.row_factory = sqlite3.Row
            except ImportError as e:
                raise PipelineError(
                    "sqlite3 not available for DatabaseSource",
                    stage_name=self.name,
                    original_error=e,
                ) from e
        else:
            raise PipelineError(
                "DatabaseSource requires either connection_factory or connection_string",
                stage_name=self.name,
            )

        judged_query = pipeline_text_or_none(self.query, 65536)
        if judged_query is None:
            raise PipelineError("query must be text",
                                stage_name=self.name)
        self.query = judged_query
        judged_params = source_params_or_none(self.params)
        if judged_params is None:
            raise PipelineError("params must be a mapping",
                                stage_name=self.name)
        self.params = judged_params
        try:
            self._cursor = self._connection.cursor()
            self._cursor.execute(self.query, self.params)
            self._result_iter = self._fetch_results()
        except Exception as e:
            raise PipelineError(
                f"Database query failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e

    def _fetch_results(self) -> Iterator[Dict[str, Any]]:
        """Fetch results as an iterator of dicts."""
        assert self._cursor is not None
        columns = []
        if self._cursor.description:
            for desc in self._cursor.description:
                from src.common.pipeline_value import (
                    pipeline_node_id_or_none)
                name = pipeline_node_id_or_none(
                    desc[0] if isinstance(desc, (list, tuple)) and desc
                    else None)
                if name is None or name in columns:
                    raise PipelineError(
                        "database columns are invalid",
                        stage_name=self.name)
                columns.append(name)

        for row in self._cursor:
            if isinstance(row, dict):
                record = source_record_copy(row)
            elif isinstance(row, (list, tuple)):
                if len(row) != len(columns):
                    raise PipelineError(
                        "database row shape is invalid",
                        stage_name=self.name)
                try:
                    record = source_record_copy(
                        dict(zip(columns, row)))
                except ValueError as e:
                    raise PipelineError(
                        "database row shape is invalid",
                        stage_name=self.name, original_error=e) from e
            elif hasattr(row, "keys"):
                try:
                    record = source_record_copy(dict(row))
                except Exception as e:
                    raise PipelineError(
                        "database row shape is invalid",
                        stage_name=self.name, original_error=e) from e
            else:
                raise PipelineError(
                    "database row shape is invalid",
                    stage_name=self.name)
            self._stats.records_read += 1
            yield record

    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all results from the query."""
        if not self._connection:
            self.open(context)
        assert self._result_iter is not None
        result: List[Dict[str, Any]] = []
        if self._buffer:
            result.extend(self._buffer)
            self._buffer.clear()
        result.extend(self._result_iter)
        return result

    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of results."""
        size = _judged_size(size, self.name)
        if not self._connection:
            self.open(context)
        assert self._result_iter is not None
        batch: List[Dict[str, Any]] = []
        while self._buffer and len(batch) < size:
            batch.append(self._buffer.pop(0))
        try:
            for _ in range(size - len(batch)):
                batch.append(next(self._result_iter))
        except StopIteration:
            pass
        return batch

    def has_more(self) -> bool:
        """Check if more results are available."""
        if not self._connection or self._closed:
            return False
        if self._buffer:
            return True
        if self._result_iter is None:
            return False
        try:
            self._buffer.append(next(self._result_iter))
            return True
        except StopIteration:
            return False

    def close(self) -> None:
        """Close the database connection."""
        if self._cursor:
            try:
                self._cursor.close()
            except Exception:
                pass
            self._cursor = None
        if self._connection:
            try:
                self._connection.close()
            except Exception:
                pass
            self._connection = None
        self._result_iter = None
        self._closed = True


class APISource(BaseSource):
    """Read data from a REST API endpoint.

    Supports pagination via offset/limit or page/per_page patterns.

    Attributes:
        url: API endpoint URL.
        method: HTTP method (GET, POST).
        headers: HTTP headers.
        params: Query parameters.
        json_body: JSON body for POST requests.
        pagination: Pagination config dict.
    """

    def __init__(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        pagination: Optional[Dict[str, Any]] = None,
        data_key: Optional[str] = None,
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "APISource",
                         batch_size=batch_size, description=description)
        judged_url = source_url_or_none(url)
        if judged_url is None:
            raise PipelineError("url must be http(s)", stage_name=self.name)
        judged_method = pipeline_enum_or_none(
            method, {"get", "post", "put", "patch", "delete"})
        if judged_method is None:
            raise PipelineError("method is not supported",
                                stage_name=self.name)
        judged_headers = source_headers_or_none(headers)
        judged_params = source_params_or_none(params)
        if judged_headers is None or judged_params is None:
            raise PipelineError(
                "headers/params must be mappings",
                stage_name=self.name)
        judged_pagination = _judged_pagination(
            pagination, self.name)
        if json_body is not None and not isinstance(json_body, dict):
            raise PipelineError("json_body must be a mapping",
                                stage_name=self.name)
        judged_data_key = (pipeline_text_or_none(data_key, 512)
                           if data_key is not None else None)
        if data_key is not None and judged_data_key is None:
            raise PipelineError("data_key must be text",
                                stage_name=self.name)
        self.url = judged_url
        self.method = judged_method.upper()
        self.headers = judged_headers
        self.params = judged_params
        try:
            self.json_body = (source_record_copy(json_body)
                              if json_body is not None else None)
        except ValueError as e:
            raise PipelineError("json_body is invalid",
                                stage_name=self.name,
                                original_error=e) from e
        self.pagination = judged_pagination
        self.data_key = judged_data_key
        self._results: List[Dict[str, Any]] = []
        self._current_index = 0
        self._page = 0
        self._total_fetched = 0
        self._last_page_size = 0

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the API source."""
        judged_url = source_url_or_none(self.url)
        if judged_url is None:
            raise PipelineError("url must be http(s)",
                                stage_name=self.name)
        self.url = judged_url
        judged_headers = source_headers_or_none(self.headers)
        if judged_headers is None:
            raise PipelineError("headers must be text mappings",
                                stage_name=self.name)
        self.headers = judged_headers
        judged_method = pipeline_enum_or_none(
            self.method, {"get", "post", "put", "patch", "delete"})
        judged_params = source_params_or_none(self.params)
        if judged_method is None or judged_params is None:
            raise PipelineError(
                "api source config is invalid", stage_name=self.name)
        self.method = judged_method.upper()
        self.params = judged_params
        self.pagination = _judged_pagination(
            self.pagination, self.name)
        if self.json_body is not None:
            if type(self.json_body) is not dict:
                raise PipelineError(
                    "json_body must be a mapping",
                    stage_name=self.name)
            try:
                self.json_body = source_record_copy(self.json_body)
            except ValueError as e:
                raise PipelineError(
                    "json_body is invalid", stage_name=self.name,
                    original_error=e) from e
        if self.data_key is not None:
            judged_data_key = pipeline_text_or_none(
                self.data_key, 512)
            if judged_data_key is None:
                raise PipelineError(
                    "data_key must be text", stage_name=self.name)
            self.data_key = judged_data_key
        self._stats = SourceStats()
        self._closed = False
        self._results.clear()
        self._current_index = 0
        self._page = 0
        self._total_fetched = 0
        self._last_page_size = 0
        # Fetch first page
        self._fetch_page()

    def _fetch_page(self) -> None:
        """Fetch the next page of results from the API."""
        request_params = dict(self.params)

        if self.pagination:
            page_param = self.pagination.get("page_param", "page")
            per_page_param = self.pagination.get("per_page_param", "per_page")
            per_page = self.pagination.get("per_page", self.batch_size)
            request_params[page_param] = self._page
            request_params[per_page_param] = per_page

        try:
            response = http_request(
                method=self.method,
                url=self.url,
                headers=self.headers,
                params=request_params if self.method == "GET" else None,
                json=self.json_body if self.method == "POST" else None,
                timeout=self.pagination.get("timeout", 30),
            )
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            raise PipelineError(
                f"API request failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e

        records = self._extract_records(data)
        content = getattr(response, "content", b"")
        self._stats.bytes_read += len(content) if isinstance(
            content, (bytes, bytearray)) else 0
        self._results.extend(records)
        self._stats.records_read += len(records)
        self._total_fetched += len(records)
        self._last_page_size = len(records)
        self._page += 1

    def _extract_records(self, data: Any) -> List[Dict[str, Any]]:
        """Extract records from API response data."""
        if self.data_key:
            current = resolve_dot_path(data, self.data_key)
            if current is MISSING:
                return []
            data = current

        if isinstance(data, list):
            return [pipeline_record_or_value(r) for r in data]
        if isinstance(data, dict):
            return [source_record_copy(data)]
        return []

    def _has_more_pages(self) -> bool:
        """Check if there are more pages to fetch."""
        try:
            pagination = _judged_pagination(
                self.pagination, self.name)
        except PipelineError:
            return False
        if not pagination:
            return False
        max_pages = pagination.get("max_pages")
        if max_pages and self._page >= max_pages:
            return False
        # More only when the last page came back full.
        per_page = pagination.get("per_page", self.batch_size)
        judged = pipeline_batch_size_or_none(per_page)
        if judged is None:
            return False
        return getattr(self, "_last_page_size", 0) >= judged

    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all records from the API."""
        if self._closed:
            self.open(context)

        while self._has_more_pages():
            self._fetch_page()

        all_results = list(self._results)
        self._current_index = len(all_results)
        return all_results

    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of records from the API."""
        size = _judged_size(size, self.name)
        if self._closed:
            self.open(context)

        # Fetch more if needed
        while (
            self._current_index + size > len(self._results)
            and self._has_more_pages()
        ):
            self._fetch_page()

        batch = self._results[self._current_index: self._current_index + size]
        self._current_index += len(batch)
        return batch

    def has_more(self) -> bool:
        """Check if there is more data to read."""
        if self._closed:
            return False
        if self._current_index < len(self._results):
            return True
        return self._has_more_pages()

    def close(self) -> None:
        """Close the API source."""
        self._closed = True


class StreamSource(BaseSource):
    """Streaming data source for continuous data feeds.

    Wraps any iterator/generator as a pipeline source,
    supporting continuous data consumption.

    Attributes:
        iterator: The iterator to read from.
    """

    def __init__(
        self,
        iterator: Iterator[Dict[str, Any]],
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "StreamSource",
                         batch_size=batch_size, description=description)
        if isinstance(iterator, (str, bytes, dict)) or \
                not hasattr(iterator, "__next__"):
            raise PipelineError(
                "iterator must be an iterator", stage_name=self.name)
        self._iterator = iterator
        self._has_more_data = True

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the stream source."""
        self._stats = SourceStats()
        self._closed = False
        self._has_more_data = True

    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all available data (dangerous for infinite streams!)."""
        if self._closed:
            self.open(context)
        result: List[Dict[str, Any]] = []
        try:
            for record in self._iterator:
                self._stats.records_read += 1
                result.append(source_record_copy(record))
        except PipelineError:
            raise
        except Exception as e:
            raise PipelineError(
                f"stream read failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e
        self._has_more_data = False
        return result

    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of records from the stream."""
        size = _judged_size(size, self.name)
        if self._closed:
            self.open(context)

        batch: List[Dict[str, Any]] = []
        try:
            for _ in range(size):
                record = next(self._iterator)
                self._stats.records_read += 1
                batch.append(source_record_copy(record))
        except StopIteration:
            self._has_more_data = False
        except PipelineError:
            raise
        except Exception as e:
            raise PipelineError(
                f"stream read failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e
        return batch

    def has_more(self) -> bool:
        """Check if the stream has more data."""
        return self._has_more_data and not self._closed

    def close(self) -> None:
        """Close the stream source."""
        closer = getattr(self._iterator, "close", None)
        if callable(closer):
            try:
                closer()
            except Exception:
                pass
        self._closed = True
        self._has_more_data = False


class MemorySource(BaseSource):
    """Data source backed by in-memory data structures.

    Useful for testing, demo pipelines, and feeding pre-loaded
    data into a pipeline.

    Attributes:
        data: The in-memory data to serve as source.
    """

    def __init__(
        self,
        data: Any,
        name: Optional[str] = None,
        batch_size: int = 100,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MemorySource",
                         batch_size=batch_size, description=description)
        if data is not None and type(data) not in (list, tuple, dict):
            raise PipelineError(
                "data must be a list, tuple, dict or None",
                stage_name=self.name)
        if type(data) in (list, tuple) and len(data) > 1000000:
            raise PipelineError("data is too large",
                                stage_name=self.name)
        self._source_data = data
        self._records: List[Dict[str, Any]] = []
        self._position = 0

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the memory source."""
        self._stats = SourceStats()
        self._closed = False
        self._position = 0
        self._records = self._normalize_data(self._source_data)
        self._stats.records_read = len(self._records)

    def _normalize_data(self, data: Any) -> List[Dict[str, Any]]:
        """Normalize input data to a list of dicts."""
        if data is None:
            return []
        if type(data) in (list, tuple):
            if len(data) > 1000000:
                raise PipelineError(
                    "data is too large", stage_name=self.name)
            return [source_record_copy(item) for item in data]
        if type(data) is dict:
            return [source_record_copy(data)]
        raise PipelineError(
            "data must be a list, tuple, dict or None",
            stage_name=self.name)

    def read(self, context: Optional[PipelineContext] = None) -> List[Dict[str, Any]]:
        """Read all records."""
        if self._closed:
            self.open(context)
        self._position = len(self._records)
        return [source_record_copy(r) for r in self._records]

    def read_batch(
        self, size: int, context: Optional[PipelineContext] = None
    ) -> List[Dict[str, Any]]:
        """Read a batch of records."""
        size = _judged_size(size, self.name)
        if self._closed:
            self.open(context)

        position = self._position
        if isinstance(position, bool) or not isinstance(position, int) \
                or position < 0:
            position = 0
        end = min(position + size, len(self._records))
        batch = [source_record_copy(r)
                 for r in self._records[position:end]]
        self._position = end
        return batch

    def has_more(self) -> bool:
        """Check if there are more records."""
        return not self._closed and self._position < len(self._records)

    def close(self) -> None:
        """Close the memory source."""
        self._closed = True
