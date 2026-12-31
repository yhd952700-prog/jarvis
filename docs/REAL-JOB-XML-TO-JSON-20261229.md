# REAL-JOB XML to JSON 2026-12-29 (line4 job 24)

Entry: `python -m src.cli xml to-json --src <文件夹> --out <输出文件夹>`

Folder of .xml files -> one .json each + manifest.json
(source/output SHA-256, corrupt or policy-rejected file failed not
abort, non-xml skipped, output-inside-source refused, cap 500,
duplicate stem _2). Each element becomes
{tag, attributes, text, children} in document order, non-whitespace
tail text kept as tail so mixed content is not silently dropped.

Mature code: existing sole exit src.common.xml_parse.parse_xml
(lxml, BSD-3-Clause, already declared in pyproject and NOTICE;
hardened parser, DOCTYPE/DTD and entity references rejected
fail-closed) parses; zero copy, zero new dependency, no self-built
XML parser. Judgement layer 0; backend+CLI true connection.
Frontend entry still owed with workbench/backend line.
Trade is only one of the jobs, not a singled-out core.
Unverified: CI terminal, full conftest, Windows real machine,
Hughes visual, frontend entry.
