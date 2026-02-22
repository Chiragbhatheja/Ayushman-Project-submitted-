from __future__ import annotations

import argparse
import json
from pathlib import Path

from claim_audio_pipeline.config import PipelineConfig
from claim_audio_pipeline.pipeline import ClaimAudioPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Insurance claim audio pipeline")
    parser.add_argument("--whisper-model", default="base", help="Whisper model name (tiny/base/small/medium/large)")
    parser.add_argument("--output-dir", default="./output", help="Directory for JSON outputs")
    parser.add_argument("--work-dir", default="./.work", help="Directory for normalized audio artifacts")
    parser.add_argument("--log-dir", default="./logs", help="Directory for debug logs")
    parser.add_argument("--language", default="en", help="Language hint for Whisper")

    subparsers = parser.add_subparsers(dest="mode", required=True)

    file_parser = subparsers.add_parser("file", help="Process uploaded audio file")
    file_parser.add_argument("--input", required=True, help="Path to input wav/mp3 file")

    mic_parser = subparsers.add_parser("mic", help="Record from microphone then process")
    mic_parser.add_argument("--duration", type=int, default=20, help="Recording duration in seconds")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = PipelineConfig(
        whisper_model_name=args.whisper_model,
        working_dir=Path(args.work_dir),
        output_dir=Path(args.output_dir),
        log_dir=Path(args.log_dir),
        language=args.language,
    )

    pipeline = ClaimAudioPipeline(config=config)

    if args.mode == "file":
        result = pipeline.process_audio_file(args.input)
    else:
        result = pipeline.process_microphone(duration_seconds=args.duration)

    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
