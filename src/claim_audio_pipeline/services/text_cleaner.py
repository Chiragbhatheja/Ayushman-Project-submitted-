from __future__ import annotations

import logging
import re


class TextCleanerService:
    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger

    def clean(self, text: str) -> str:
        self.logger.debug("Cleaning transcript text")
        cleaned = text.lower().strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned

    def to_readable_text(self, text: str) -> str:
        normalized = self.clean(text)
        if not normalized:
            return ""

        readable = normalized
        replacements = {
            " i ": " I ",
            " i'": " I'",
            " im ": " I'm ",
            " ive ": " I've ",
            " cant ": " can't ",
            " dont ": " don't ",
            " didnt ": " didn't ",
            "wanna": "want to",
            "gonna": "going to",
        }
        for source, target in replacements.items():
            readable = readable.replace(source, target)

        readable = readable.strip()
        if readable and readable[-1] not in ".!?":
            readable = f"{readable}."

        parts = re.split(r"([.!?]\s*)", readable)
        rebuilt: list[str] = []
        for idx in range(0, len(parts), 2):
            sentence = parts[idx].strip()
            punctuation = parts[idx + 1] if idx + 1 < len(parts) else ""
            if sentence:
                sentence = sentence[0].upper() + sentence[1:]
                rebuilt.append(sentence + punctuation)

        result = "".join(rebuilt).strip()
        return result or readable
