from __future__ import annotations

import argparse
import json
from pathlib import Path

from claim_audio_pipeline.config import PipelineConfig
from claim_audio_pipeline.document_pipeline import DocumentProcessingPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Invoice/document processing pipeline")
    parser.add_argument("--output-dir", default="./output", help="Directory for JSON outputs")
    parser.add_argument("--work-dir", default="./.work", help="Directory for intermediate artifacts")
    parser.add_argument("--log-dir", default="./logs", help="Directory for debug logs")

    subparsers = parser.add_subparsers(dest="mode", required=True)

    doc_parser = subparsers.add_parser("document", help="Process invoice or document file (image/PDF)")
    doc_parser.add_argument("--input", required=True, help="Path to invoice/document file (jpg/png/pdf)")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = PipelineConfig(
        working_dir=Path(args.work_dir),
        output_dir=Path(args.output_dir),
        log_dir=Path(args.log_dir),
    )

    pipeline = DocumentProcessingPipeline(config=config)

    if args.mode == "document":
        result = pipeline.process_document(args.input)
    else:
        parser.print_help()
        return

    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
