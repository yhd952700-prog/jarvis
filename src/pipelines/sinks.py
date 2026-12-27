"""
Data sink (destination) stages for Jarvis AI OS pipelines.

Provides various output destinations for pipeline results.
Each sink supports batch writing, flushing, and cleanup.

Sinks:
    - FileSink: Write to file (txt, csv, json)
    - DatabaseSink: Write to SQL database
    - APISink: Send data to REST API
    - MemorySink: Store in memory system
    - ConsoleSink: Print to console
    - MultiSink: Write to multiple sinks simultaneously
"""

from __future__ import annotations

import csv
import json
import logging
import os
import re
import sys
from abc import abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, TextIO

from src.common.chunking import chunked_batches
from src.common.http_client import http_request

from src.common.pipeline_value import (
    pipeline_batch_size_or_none, pipeline_enum_or_none, pipeline_flag_or_none,
    pipeline_path_or_none,
    pipeline_records_or_none, pipeline_status_ok,
    pipeline_text_or_none, pipeline_timeout_or_none,
    sink_records_or_none, source_headers_or_none,
    source_url_or_none)

from .base import (PipelineContext, PipelineError, PipelineStage,
                   validate_text_encoding)

logger = logging.getLogger(__name__)

#: SQL 标识符白名单：表名/列名来自配置或首条记录键，绝不允许拼接任意文本
#: （否则 ``INSERT INTO {table}({cols})`` 就是一个注入面）。
_SQL_IDENTIFIER = re.compile(r"^[A-Za-z_]\w*$", re.ASCII)


def _assert_sql_identifier(value: Any, kind: str) -> str:
    text = value if isinstance(value, str) else ""
    if not _SQL_IDENTIFIER.fullmatch(text):
        raise PipelineError(
            f"unsafe SQL {kind} identifier "
            "(only [A-Za-z_][A-Za-z0-9_]* is allowed)",
            stage_name="DatabaseSink")
    return text


Record = Dict[str, Any]
Records = List[Record]


@dataclass
class SinkStats:
    """Statistics for a sink write operation.

    Attributes:
        records_written: Total records successfully written.
        records_failed: Records that failed to write.
        bytes_written: Total bytes written (if applicable).
        batches: Number of batches written.
    """

    records_written: int = 0
    records_failed: int = 0
    bytes_written: int = 0
    batches: int = 0


class BaseSink(PipelineStage[Records, Records]):
    """Abstract base class for all data sinks.

    Data sinks are pipeline stages that write data to an external
    destination. They pass their input through as output, so they
    can be placed mid-pipeline for tee/branch scenarios.

    Subclasses must implement: open(), write_batch(), flush(), close().
    """

    def __init__(
        self,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name, description=description)
        self._stats = SinkStats()
        self._is_open = False
        self._buffer: Records = []

    def process(self, data: Records, context: PipelineContext) -> Records:
        """Write data to the sink and pass it through.

        Args:
            data: Records to write.
            context: Pipeline context.

        Returns:
            The same records (pass-through).
        """
        if context is None or not callable(
                getattr(context, "set_variable", None)):
            raise PipelineError(
                "Sink context is invalid", stage_name=self.name)
        self._stats = SinkStats()
        records = sink_records_or_none(data)
        if records is None:
            raise PipelineError(
                "Sink input must be a list of records",
                stage_name=self.name)

        try:
            self.open(context)
            if records:
                self.write_batch(records, context)
            self.flush()
        finally:
            self.close()

        context.set_variable(f"{self.name}_stats", self._stats)
        return records  # Pass through

    @abstractmethod
    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open the sink for writing.

        Args:
            context: Optional pipeline context.
        """
        ...

    @abstractmethod
    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write a batch of records.

        Args:
            records: List of records to write.
            context: Optional pipeline context.

        Returns:
            Number of records successfully written.
        """
        ...

    @abstractmethod
    def flush(self) -> None:
        """Flush any buffered data to the destination."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Close the sink and release resources."""
        ...


class FileSink(BaseSink):
    """Write records to a file in various formats.

    Supported formats: txt, csv, json, jsonl.

    Attributes:
        file_path: Path to the output file.
        file_format: Output format ('auto', 'txt', 'csv', 'json', 'jsonl').
        encoding: File encoding.
        mode: File write mode ('w' for overwrite, 'a' for append).
        csv_delimiter: Delimiter for CSV output.
        indent: JSON indentation (None for compact).
    """

    SUPPORTED_FORMATS = {"auto", "txt", "csv", "json", "jsonl"}

    def __init__(
        self,
        file_path: str,
        file_format: str = "auto",
        encoding: str = "utf-8",
        mode: str = "w",
        csv_delimiter: str = ",",
        indent: Optional[int] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        judged_path = pipeline_path_or_none(file_path)
        if judged_path is None:
            raise PipelineError("file_path must be a path",
                                stage_name="FileSink")
        judged_format = pipeline_enum_or_none(
            file_format, FileSink.SUPPORTED_FORMATS)
        if judged_format is None:
            raise PipelineError("Unsupported file format",
                                stage_name="FileSink")
        if mode not in ("w", "a"):
            raise PipelineError("mode must be 'w' or 'a'",
                                stage_name="FileSink")
        if indent is not None and (
                isinstance(indent, bool)
                or not isinstance(indent, int)
                or not 0 <= indent <= 16):
            raise PipelineError("indent must be a small integer",
                                stage_name="FileSink")
        super().__init__(name=name or "FileSink",
                         description=description)
        self.file_path = judged_path
        self.file_format = judged_format
        self.encoding = validate_text_encoding(encoding, self.name)
        self.mode = mode
        from src.common.csv_value import csv_delimiter_or_none
        delimiter = csv_delimiter_or_none(csv_delimiter)
        if delimiter is None:
            raise PipelineError(
                "csv_delimiter 须为单字符分隔符",
                stage_name=self.name)
        self.csv_delimiter = delimiter
        self.indent = indent
        self._file: Optional[TextIO] = None
        self._csv_writer: Optional[csv.DictWriter] = None
        self._header_written = False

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
        }
        detected = fmt_map.get(ext)
        if detected is None:
            raise PipelineError(
                "Cannot detect format from extension",
                stage_name=self.name)
        return detected

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open the output file."""
        self.close()
        self._stats = SinkStats()
        self._header_written = False
        judged_path = pipeline_path_or_none(self.file_path)
        if judged_path is None or self.mode not in ("w", "a"):
            raise PipelineError("FileSink configuration is invalid",
                                stage_name=self.name)
        self.file_path = judged_path
        self.encoding = validate_text_encoding(self.encoding, self.name)
        self._detect_format()
        if os.path.isdir(self.file_path):
            raise PipelineError("FileSink path is a directory",
                                stage_name=self.name)
        try:
            directory = os.path.dirname(self.file_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
            self._file = open(self.file_path, mode=self.mode,
                              encoding=self.encoding, newline="")
        except OSError as e:
            raise PipelineError(
                f"Failed to open file: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write a batch of records to the file."""
        if not self._is_open or not self._file:
            raise PipelineError("FileSink is not open", stage_name=self.name)
        judged = sink_records_or_none(records)
        if judged is None:
            raise PipelineError(
                "records must be a list of records",
                stage_name=self.name)
        records = judged
        fmt = self._detect_format()
        written = 0

        try:
            if fmt == "txt":
                written = self._write_txt(records)
            elif fmt == "csv":
                written = self._write_csv(records)
            elif fmt == "json":
                written = self._write_json(records)
            elif fmt == "jsonl":
                written = self._write_jsonl(records)

            self._stats.batches += 1
            return written
        except Exception as e:
            self._stats.records_failed += len(records)
            raise PipelineError(
                f"Failed to write to file: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e

    def _write_txt(self, records: Records) -> int:
        """Write records as text lines."""
        assert self._file is not None
        lines = []
        for record in records:
            content = record.get("content") if isinstance(
                record, dict) else None
            if isinstance(content, str):
                lines.append(content)
            elif isinstance(content, (int, float)) and not isinstance(
                    content, bool):
                lines.append(str(content))
            elif "content" in record:
                raise PipelineError(
                    "txt content must be text", stage_name=self.name)
            else:
                lines.append(json.dumps(record, ensure_ascii=False))
        count = 0
        for line in lines:
            self._file.write(line + "\n")
            count += 1
        self._stats.records_written += count
        return count

    def _write_csv(self, records: Records) -> int:
        """Write records as CSV rows."""
        assert self._file is not None
        if not records:
            return 0

        from src.common.csv_value import (csv_cell,
                                          csv_fieldnames_or_none)
        fieldnames = csv_fieldnames_or_none(records)
        if fieldnames is None:
            raise PipelineError(
                "CSV 记录须为文本键 dict", stage_name=self.name)
        if self._csv_writer is None:
            self._csv_writer = csv.DictWriter(
                self._file, fieldnames=fieldnames,
                delimiter=self.csv_delimiter)
            if not self._header_written:
                self._csv_writer.writerow(
                    {name: csv_cell(name) for name in fieldnames})
                self._header_written = True
        elif not set(fieldnames) <= set(self._csv_writer.fieldnames):
            # 表头已落盘，后批新列整批拒收，绝不半批写入。
            raise PipelineError(
                "CSV 后批出现新列，整批拒收", stage_name=self.name)

        count = 0
        for record in records:
            self._csv_writer.writerow(
                {name: csv_cell(record.get(name))
                 for name in self._csv_writer.fieldnames})
            count += 1
        self._stats.records_written += count
        return count

    def _write_json(self, records: Records) -> int:
        """Write records as a JSON array."""
        assert self._file is not None
        content = json.dumps(records, indent=self.indent, ensure_ascii=False)
        self._file.write(content)
        self._stats.records_written += len(records)
        self._stats.bytes_written += len(content.encode(self.encoding))
        return len(records)

    def _write_jsonl(self, records: Records) -> int:
        """Write records as JSON Lines (one object per line)."""
        assert self._file is not None
        lines = [json.dumps(record, ensure_ascii=False)
                 for record in records]
        count = 0
        for line in lines:
            self._file.write(line + "\n")
            count += 1
            self._stats.bytes_written += len(line.encode(self.encoding)) + 1
        self._stats.records_written += count
        return count

    def flush(self) -> None:
        """Flush the file buffer."""
        if self._file:
            self._file.flush()

    def close(self) -> None:
        """Close the file."""
        if self._file and not self._file.closed:
            self._file.close()
        self._file = None
        self._csv_writer = None
        self._is_open = False


class DatabaseSink(BaseSink):
    """Write records to a SQL database table.

    Attributes:
        table_name: Name of the target table.
        connection_factory: Callable returning a DB connection.
        connection_string: SQLite connection string (alternative to factory).
        batch_size: Number of records per insert batch.
    """

    def __init__(
        self,
        table_name: str,
        connection_factory: Optional[Any] = None,
        connection_string: Optional[str] = None,
        batch_size: int = 100,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "DatabaseSink",
                         description=description)
        if connection_factory is not None and not callable(
                connection_factory):
            raise PipelineError(
                "connection_factory must be callable",
                stage_name=self.name)
        if connection_string is not None and pipeline_text_or_none(
                connection_string, 4096) is None:
            raise PipelineError(
                "connection_string must be text", stage_name=self.name)
        judged_batch = pipeline_batch_size_or_none(batch_size)
        if judged_batch is None:
            raise PipelineError(
                "batch_size must be a positive integer",
                stage_name=self.name)
        self.table_name = table_name
        self.connection_factory = connection_factory
        self.connection_string = connection_string
        self.batch_size = judged_batch
        self._connection = None
        self._cursor = None

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open database connection."""
        self._stats = SinkStats()

        self.close()
        try:
            if self.connection_factory:
                if not callable(self.connection_factory):
                    raise PipelineError(
                        "connection_factory must be callable",
                        stage_name=self.name)
                self._connection = self.connection_factory()
            elif self.connection_string:
                if pipeline_text_or_none(
                        self.connection_string, 4096) is None:
                    raise PipelineError(
                        "connection_string must be text",
                        stage_name=self.name)
                import sqlite3
                self._connection = sqlite3.connect(
                    self.connection_string)
            else:
                raise PipelineError(
                    "DatabaseSink requires connection_factory "
                    "or connection_string",
                    stage_name=self.name,
                )
            self._cursor = self._connection.cursor()
        except PipelineError:
            self.close()
            raise
        except Exception as e:
            self.close()
            raise PipelineError(
                f"Database connection failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write a batch of records to the database."""
        if not self._is_open or not self._connection or not self._cursor:
            raise PipelineError("DatabaseSink is not open", stage_name=self.name)

        judged = sink_records_or_none(records)
        if judged is None:
            raise PipelineError(
                "records must be a list of records",
                stage_name=self.name)
        records = judged
        judged_batch = pipeline_batch_size_or_none(self.batch_size)
        if judged_batch is None:
            raise PipelineError(
                "batch_size must be a positive integer",
                stage_name=self.name)
        self.batch_size = judged_batch
        if not records:
            return 0
        for record in records:
            for value in record.values():
                if value is not None and not isinstance(
                        value, (str, int, float, bytes)) or isinstance(
                        value, bool):
                    raise PipelineError(
                        "database values must be scalar",
                        stage_name=self.name)

        total_written = 0
        for batch in chunked_batches(records, self.batch_size):
            try:
                written = self._insert_batch(batch)
                total_written += written
                self._stats.batches += 1
            except PipelineError:
                self._stats.records_failed += len(batch)
                raise
            except Exception as e:
                self._stats.records_failed += len(batch)
                raise PipelineError(
                    f"Database insert failed: {type(e).__name__}",
                    stage_name=self.name, original_error=e) from e

        self._stats.records_written += total_written
        return total_written

    def _insert_batch(self, records: Records) -> int:
        """Insert a single batch of records."""
        assert self._cursor is not None
        if not records:
            return 0

        judged = pipeline_records_or_none(records)
        if judged is None or not judged:
            raise PipelineError(
                "records must be a list of records",
                stage_name=self.name)
        records = judged
        columns = list(records[0].keys())
        column_set = set(columns)
        if any(set(r.keys()) != column_set for r in records):
            raise PipelineError(
                "records must share the same columns",
                stage_name=self.name)
        table = _assert_sql_identifier(self.table_name, "table")
        for column in columns:
            _assert_sql_identifier(column, "column")
        placeholders = ", ".join(["?"] * len(columns))
        column_list = ", ".join(columns)
        sql = f"INSERT INTO {table} ({column_list}) VALUES ({placeholders})"

        values = [tuple(r.get(col) for col in columns) for r in records]
        self._cursor.executemany(sql, values)
        self._connection.commit()
        return len(records)

    def flush(self) -> None:
        """Commit any pending transactions."""
        if self._connection:
            try:
                self._connection.commit()
            except Exception:
                pass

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
        self._is_open = False


class APISink(BaseSink):
    """Send records to a REST API endpoint.

    Attributes:
        url: API endpoint URL.
        method: HTTP method (POST, PUT, PATCH).
        headers: HTTP headers.
        batch_mode: Whether to send all records in one request or individually.
        timeout: Request timeout in seconds.
    """

    def __init__(
        self,
        url: str,
        method: str = "POST",
        headers: Optional[Dict[str, str]] = None,
        batch_mode: bool = True,
        timeout: int = 30,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "APISink", description=description)
        if source_url_or_none(url) is None:
            raise PipelineError("url must be http(s) text",
                                stage_name=self.name)
        judged_method = pipeline_enum_or_none(
            method, {"post", "put", "patch", "delete", "get"})
        if judged_method is None:
            raise PipelineError("method is not supported",
                                stage_name=self.name)
        judged_headers = source_headers_or_none(headers)
        if judged_headers is None:
            raise PipelineError("headers must be a mapping",
                                stage_name=self.name)
        if pipeline_flag_or_none(batch_mode) is None:
            raise PipelineError("batch_mode must be a boolean",
                                stage_name=self.name)
        judged_timeout = pipeline_timeout_or_none(timeout)
        if judged_timeout is None:
            raise PipelineError("timeout is invalid",
                                stage_name=self.name)
        self.url = url
        self.method = judged_method.upper()
        self.headers = judged_headers
        self.batch_mode = batch_mode
        self.timeout = judged_timeout

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the API sink."""
        self._stats = SinkStats()
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Send records to the API."""
        if not self._is_open:
            raise PipelineError("APISink is not open", stage_name=self.name)
        judged = sink_records_or_none(records)
        if judged is None or source_url_or_none(self.url) is None or \
                pipeline_enum_or_none(
                    self.method,
                    {"post", "put", "patch", "delete", "get"}) is None or \
                source_headers_or_none(self.headers) is None or \
                pipeline_flag_or_none(self.batch_mode) is None or \
                pipeline_timeout_or_none(self.timeout) is None:
            raise PipelineError("APISink configuration is invalid",
                                stage_name=self.name)
        records = judged
        self.headers = source_headers_or_none(self.headers)
        self.timeout = pipeline_timeout_or_none(self.timeout)

        try:
            if self.batch_mode:
                payload = records
                response = http_request(
                    method=self.method,
                    url=self.url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                written = len(records)
            else:
                written = 0
                for record in records:
                    response = http_request(
                        method=self.method,
                        url=self.url,
                        headers=self.headers,
                        json=record,
                        timeout=self.timeout,
                    )
                    ok = pipeline_status_ok(
                        getattr(response, "status_code", None))
                    if ok is True:
                        written += 1
                    else:
                        self._stats.records_failed += 1

            self._stats.records_written += written
            self._stats.batches += 1
            return written

        except Exception as e:
            self._stats.records_failed += len(records) if self.batch_mode else 1
            raise PipelineError(
                f"API request failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e

    def flush(self) -> None:
        """No-op for API sink (data is sent immediately)."""

    def close(self) -> None:
        """Close the API sink."""
        self._is_open = False


class MemorySink(BaseSink):
    """Store records in an in-memory list.

    Useful for testing, accumulating results, or building
    intermediate data stores in a pipeline.

    Attributes:
        store: Optional external list to write to.
    """

    def __init__(
        self,
        store: Optional[Records] = None,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MemorySink", description=description)
        if store is not None and type(store) is not list:
            raise PipelineError("store must be a list",
                                stage_name=self.name)
        self._external_store = store
        self._internal_store: Records = []

    @property
    def data(self) -> Records:
        """Copy of stored data; live rows never handed out."""
        store = (self._external_store
                 if self._external_store is not None
                 else self._internal_store)
        judged = sink_records_or_none(store)
        return judged if judged is not None else []

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the memory sink."""
        self._stats = SinkStats()
        if self._external_store is None:
            self._internal_store.clear()
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write records to memory."""
        if not self._is_open:
            raise PipelineError("MemorySink is not open", stage_name=self.name)

        judged = sink_records_or_none(records)
        if judged is None:
            raise PipelineError(
                "records must be a list of records",
                stage_name=self.name)
        records = judged
        if self._external_store is not None and type(
                self._external_store) is not list:
            raise PipelineError("store must be a list",
                                stage_name=self.name)
        store = self._external_store if self._external_store is not None else self._internal_store
        store.extend(records)
        self._stats.records_written += len(records)
        self._stats.batches += 1
        return len(records)

    def flush(self) -> None:
        """No-op for memory sink."""

    def close(self) -> None:
        """Close the memory sink."""
        self._is_open = False

    def clear(self) -> None:
        """Clear all stored data."""
        if type(self._external_store) is list:
            self._external_store.clear()
        else:
            self._internal_store.clear()


class ConsoleSink(BaseSink):
    """Print records to the console (stdout).

    Attributes:
        format: Output format ('json', 'table', 'line').
        pretty_print: Whether to pretty-print JSON output.
        stream: Output stream (stdout or stderr).
    """

    def __init__(
        self,
        output_format: str = "json",
        pretty_print: bool = True,
        stream: str = "stdout",
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "ConsoleSink", description=description)
        judged_format = pipeline_enum_or_none(
            output_format, {"json", "table", "line"})
        if judged_format is None:
            raise PipelineError("output_format is not supported",
                                stage_name=self.name)
        if pipeline_flag_or_none(pretty_print) is None:
            raise PipelineError("pretty_print must be a boolean",
                                stage_name=self.name)
        judged_stream = pipeline_enum_or_none(
            stream, {"stdout", "stderr"})
        if judged_stream is None:
            raise PipelineError("stream must be stdout or stderr",
                                stage_name=self.name)
        self.output_format = judged_format
        self.pretty_print = pretty_print
        self._stream_name = judged_stream
        self._stream: Optional[TextIO] = None

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Initialize the console sink."""
        self._stats = SinkStats()
        judged_stream = pipeline_enum_or_none(
            self._stream_name, {"stdout", "stderr"})
        if judged_stream is None:
            raise PipelineError("stream must be stdout or stderr",
                                stage_name=self.name)
        self._stream_name = judged_stream
        self._stream = sys.stdout if self._stream_name == "stdout" else sys.stderr
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write records to the console."""
        if not self._is_open or not self._stream:
            raise PipelineError("ConsoleSink is not open", stage_name=self.name)

        judged = sink_records_or_none(records)
        judged_format = pipeline_enum_or_none(
            self.output_format, {"json", "table", "line"})
        if judged is None or judged_format is None or \
                pipeline_flag_or_none(self.pretty_print) is None:
            raise PipelineError("ConsoleSink configuration is invalid",
                                stage_name=self.name)
        records = judged
        self.output_format = judged_format
        try:
            if self.output_format == "json":
                indent = 2 if self.pretty_print else None
                output = json.dumps(
                    records, indent=indent, ensure_ascii=False)
            elif self.output_format == "table":
                from src.common.text_table import render_record_table
                output = render_record_table(records)
            else:
                output = "\n".join(
                    json.dumps(record, ensure_ascii=False)
                    for record in records)
        except Exception as e:
            raise PipelineError(
                f"Console render failed: {type(e).__name__}",
                stage_name=self.name, original_error=e) from e
        print(output, file=self._stream)

        self._stats.records_written += len(records)
        self._stats.batches += 1
        return len(records)

    def _print_table(self, records: Records) -> None:
        """Print records as a simple table（单出口 text_table，rich 计宽）。"""
        assert self._stream is not None
        from src.common.text_table import render_record_table

        print(render_record_table(records), file=self._stream)

    def flush(self) -> None:
        """Flush the output stream."""
        if self._stream:
            self._stream.flush()

    def close(self) -> None:
        """Close the console sink (does not actually close stdout/stderr)."""
        self._is_open = False
        self._stream = None


class MultiSink(BaseSink):
    """Write to multiple sinks simultaneously.

    Fan-out pattern: each record is written to all child sinks.
    If any sink fails, the error is tracked but other sinks continue.

    Attributes:
        sinks: List of sink instances to write to.
        fail_fast: If True, raise on first sink failure. If False, continue.
    """

    def __init__(
        self,
        sinks: List[BaseSink],
        fail_fast: bool = False,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "MultiSink", description=description)
        if not isinstance(sinks, (list, tuple)) or not sinks or any(
                not isinstance(sink, BaseSink) for sink in sinks):
            raise PipelineError("sinks must be a list of sinks",
                                stage_name=self.name)
        if pipeline_flag_or_none(fail_fast) is None:
            raise PipelineError("fail_fast must be a boolean",
                                stage_name=self.name)
        self.sinks = list(sinks)
        self.fail_fast = fail_fast

    def open(self, context: Optional[PipelineContext] = None) -> None:
        """Open all child sinks."""
        self._stats = SinkStats()
        if not isinstance(self.sinks, (list, tuple)) or not self.sinks \
                or any(not isinstance(sink, BaseSink)
                       for sink in self.sinks) or \
                pipeline_flag_or_none(self.fail_fast) is None:
            raise PipelineError("sinks must be a list of sinks",
                                stage_name=self.name)
        errors = []
        opened = []
        for sink in self.sinks:
            try:
                sink.open(context)
                opened.append(sink)
            except Exception as e:
                errors.append(type(e).__name__)
                if self.fail_fast:
                    for done in opened:
                        try:
                            done.close()
                        except Exception:
                            pass
                    raise PipelineError(
                        f"Failed to open sink: {type(e).__name__}",
                        stage_name=self.name, original_error=e) from e
        if errors and not opened:
            raise PipelineError(
                "All sinks failed to open", stage_name=self.name)
        if errors:
            logger.warning(
                "MultiSink: some sinks failed to open: %s", errors)
        self._is_open = True

    def write_batch(
        self, records: Records, context: Optional[PipelineContext] = None
    ) -> int:
        """Write records to all child sinks."""
        if not self._is_open:
            raise PipelineError("MultiSink is not open", stage_name=self.name)

        judged = sink_records_or_none(records)
        if judged is None or not isinstance(
                self.sinks, (list, tuple)) or not self.sinks or any(
                not isinstance(sink, BaseSink)
                for sink in self.sinks) or \
                pipeline_flag_or_none(self.fail_fast) is None:
            raise PipelineError("MultiSink configuration is invalid",
                                stage_name=self.name)
        records = judged
        total_written = 0
        failures = 0
        for sink in self.sinks:
            try:
                written = sink.write_batch(records, context)
                if isinstance(written, bool) or not isinstance(
                        written, int) or written < 0:
                    raise PipelineError(
                        "sink returned an invalid count",
                        stage_name=self.name)
                total_written = max(total_written, written)
            except Exception as e:
                failures += 1
                self._stats.records_failed += len(records)
                if self.fail_fast:
                    raise PipelineError(
                        f"Sink failed: {type(e).__name__}",
                        stage_name=self.name, original_error=e) from e
                logger.error(
                    "MultiSink: sink failed: %s", type(e).__name__)

        if records and failures == len(self.sinks):
            raise PipelineError(
                "All sinks failed to write", stage_name=self.name)
        self._stats.records_written += total_written
        self._stats.batches += 1
        return total_written

    def flush(self) -> None:
        """Flush all child sinks."""
        for sink in self.sinks:
            try:
                sink.flush()
            except Exception as e:
                logger.error(
                    "MultiSink: flush failed: %s", type(e).__name__)

    def close(self) -> None:
        """Close all child sinks."""
        for sink in self.sinks:
            try:
                sink.close()
            except Exception as e:
                logger.error(
                    "MultiSink: close failed: %s", type(e).__name__)
        self._is_open = False
