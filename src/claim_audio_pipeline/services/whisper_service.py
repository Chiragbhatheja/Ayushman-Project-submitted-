from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import soundfile as sf
import whisper


class WhisperService:
    _model_cache: dict[str, whisper.Whisper] = {}

    def __init__(self, model_name: str, logger: logging.Logger) -> None:
        self.model_name = model_name
        self.logger = logger
        self.model = self._get_or_load_model(model_name)

    def _get_or_load_model(self, model_name: str) -> whisper.Whisper:
        if model_name in WhisperService._model_cache:
            self.logger.info("Whisper model cache hit: %s", model_name)
            return WhisperService._model_cache[model_name]

        self.logger.info("Loading Whisper model: %s", model_name)
        model = whisper.load_model(model_name)
        WhisperService._model_cache[model_name] = model
        self.logger.info("Whisper model loaded: %s", model_name)
        return model

    def transcribe(self, audio_path: Path, language: str | None = "en") -> tuple[str, dict, float]:
        self.logger.info("Transcription start: %s", audio_path)
        audio, sample_rate = sf.read(str(audio_path), dtype="float32")
        if audio.ndim > 1:
            audio = np.mean(audio, axis=1)

        if sample_rate != 16000:
            raise ValueError(f"Expected 16kHz normalized WAV, got sample_rate={sample_rate}")

        result = self.model.transcribe(audio, language=language, verbose=False)

        transcript = (result.get("text") or "").strip()
        segments = result.get("segments") or []

        if not segments:
            stt_confidence = 0.0
        else:
            seg_confidences = []
            for segment in segments:
                no_speech_prob = float(segment.get("no_speech_prob", 0.5))
                seg_confidences.append(max(0.0, min(1.0, 1.0 - no_speech_prob)))
            stt_confidence = round(sum(seg_confidences) / len(seg_confidences), 3)

        self.logger.info("Transcription complete chars=%s stt_confidence=%s", len(transcript), stt_confidence)
        return transcript, result, stt_confidence
