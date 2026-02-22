from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class PipelineConfig:
    whisper_model_name: str = "base"
    working_dir: Path = Path("./.work")
    output_dir: Path = Path("./output")
    log_dir: Path = Path("./logs")
    language: str | None = "en"

    def ensure_dirs(self) -> None:
        self.working_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
