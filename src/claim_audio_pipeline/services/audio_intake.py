from __future__ import annotations

import logging
import uuid
from pathlib import Path

import librosa
import noisereduce as nr
import numpy as np
import sounddevice as sd
import soundfile as sf


class AudioIntakeService:
    def __init__(self, working_dir: Path, logger: logging.Logger) -> None:
        self.working_dir = working_dir
        self.logger = logger
        self.working_dir.mkdir(parents=True, exist_ok=True)

    def ingest_file(self, file_path: str | Path) -> Path:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Audio file not found: {path}")

        self.logger.info("Audio intake: ingest file path=%s", path)
        normalized_path = self._normalize_to_wav(path)
        self.logger.info("Audio normalized: %s", normalized_path)
        return normalized_path

    def record_microphone(self, duration_seconds: int, sample_rate: int = 16000) -> Path:
        self.logger.info("Audio intake: recording microphone duration=%ss sample_rate=%s", duration_seconds, sample_rate)
        if duration_seconds <= 0:
            raise ValueError("duration_seconds must be > 0")

        frames = int(duration_seconds * sample_rate)
        recording = sd.rec(frames, samplerate=sample_rate, channels=1, dtype="float32")
        sd.wait()
        recording = np.squeeze(recording)

        output_path = self.working_dir / f"mic_{uuid.uuid4().hex}.wav"
        sf.write(output_path, recording, sample_rate)
        self.logger.info("Microphone recording saved: %s", output_path)

        normalized_path = self._normalize_to_wav(output_path)
        self.logger.info("Microphone audio normalized: %s", normalized_path)
        return normalized_path

    def get_audio_duration_seconds(self, audio_path: Path) -> float:
        info = sf.info(str(audio_path))
        if info.samplerate == 0:
            return 0.0
        return round(float(info.frames) / float(info.samplerate), 2)

    def _normalize_to_wav(self, input_path: Path, target_sr: int = 16000) -> Path:
        self.logger.debug("Normalizing audio to 16k mono WAV input=%s", input_path)
        audio, _ = librosa.load(str(input_path), sr=target_sr, mono=True)

        trimmed_audio, _ = librosa.effects.trim(audio, top_db=25)
        if trimmed_audio.size > 0:
            audio = trimmed_audio

        self.logger.debug("Applying noise reduction")
        audio = nr.reduce_noise(y=audio, sr=target_sr, stationary=True, prop_decrease=0.75)

        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0:
            audio = (audio / peak) * 0.95

        out_path = self.working_dir / f"normalized_{uuid.uuid4().hex}.wav"
        sf.write(out_path, audio, target_sr, subtype="PCM_16")
        return out_path
