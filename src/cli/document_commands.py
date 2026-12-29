"""CLI: ``docs convert`` -- folder of documents to Markdown deliverables."""
from __future__ import annotations

import argparse
import json


def register_document_commands(sub) -> None:
    p = sub.add_parser("docs", help="document jobs (real conversion)")
    p_sub = p.add_subparsers(dest="docs_command", required=True)
    p_convert = p_sub.add_parser(
        "convert", help="convert a folder of documents to Markdown + manifest"
    )
    p_convert.add_argument("--src", required=True, help="source folder")
    p_convert.add_argument("--out", required=True, help="output folder")


def handle_document_command(args: argparse.Namespace) -> int:
    if args.docs_command == "convert":
        from src.documents.convert_job import convert_folder

        try:
            manifest = convert_folder(args.src, args.out)
        except ValueError as exc:
            print(json.dumps({"error": str(exc)}, ensure_ascii=False))
            return 1
        print(json.dumps(
            {k: manifest[k] for k in
             ("job", "converted", "failed", "skipped", "output_dir")},
            ensure_ascii=False,
        ))
        return 0
    return 1
