from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from PIL import Image

from ocr_service.config.settings import Settings
from ocr_service.providers.base import (
    OCRProvider,
    OCRProviderError,
    ProviderHealth,
    ProviderLineResult,
    ProviderLinesResult,
    ProviderTextResult,
)


@dataclass(frozen=True)
class PaddleOCRProvider(OCRProvider):
    settings: Settings

    @property
    def name(self) -> str:
        return "paddle"

    def health(self) -> ProviderHealth:
        try:
            self._get_engine(
                self.settings.paddle_language,
                self.settings.paddle_use_angle_cls,
            )
        except Exception as exc:
            return ProviderHealth(
                status="degraded",
                provider=self.name,
                detail=f"paddle provider unavailable: {exc}",
            )
        return ProviderHealth(
            status="ok",
            provider=self.name,
            detail="paddle provider ready",
        )

    def read_text(self, image: Image.Image, *, profile: str, allowlist: str | None) -> ProviderTextResult:
        lines_result = self.read_lines(image, profile=profile, allowlist=allowlist)
        if not lines_result.lines:
            return ProviderTextResult(text="", confidence=0.0, provider=self.name)
        merged_text = "\n".join(line.text for line in lines_result.lines if line.text)
        average_confidence = sum(line.confidence for line in lines_result.lines) / len(lines_result.lines)
        return ProviderTextResult(
            text=merged_text,
            confidence=average_confidence,
            provider=self.name,
        )

    def read_lines(self, image: Image.Image, *, profile: str, allowlist: str | None) -> ProviderLinesResult:
        del profile
        try:
            engine = self._get_engine(
                self.settings.paddle_language,
                self.settings.paddle_use_angle_cls,
            )
            result = engine.predict(
                _to_engine_input(image),
                use_doc_orientation_classify=self.settings.paddle_use_angle_cls,
                use_textline_orientation=self.settings.paddle_use_angle_cls,
            )
        except Exception as exc:
            raise OCRProviderError(f"paddle OCR inference failed: {exc}") from exc

        lines: list[ProviderLineResult] = []
        for item in _iter_result_items(result):
            extracted = _parse_predict_item(item)
            if extracted is not None:
                lines.extend(_build_lines(extracted, allowlist))
                continue

        if lines:
            lines.sort(key=_line_sort_key)
            return ProviderLinesResult(lines=tuple(lines), provider=self.name)

        for block in result or []:
            for item in block or []:
                if len(item) != 2:
                    continue
                points, payload = item
                if not isinstance(payload, (list, tuple)) or len(payload) != 2:
                    continue
                text = str(payload[0])
                if allowlist:
                    text = "".join(char for char in text if char in allowlist)
                    if not text:
                        continue
                confidence = float(payload[1])
                bounds = _points_to_bounds(points)
                lines.append(
                    ProviderLineResult(
                        text=text,
                        confidence=confidence,
                        bounds=bounds,
                    )
                )
        lines.sort(key=_line_sort_key)
        return ProviderLinesResult(lines=tuple(lines), provider=self.name)

    @staticmethod
    @lru_cache(maxsize=1)
    def _get_engine(language: str, use_angle_cls: bool):
        from paddleocr import PaddleOCR

        return PaddleOCR(
            lang=language,
            use_doc_orientation_classify=use_angle_cls,
            use_doc_unwarping=False,
            use_textline_orientation=use_angle_cls,
        )


def _iter_result_items(result):
    if result is None:
        return ()
    if isinstance(result, list):
        return result
    return list(result)


def _parse_predict_item(item):
    if not hasattr(item, "get"):
        return None
    texts = item.get("rec_texts")
    scores = item.get("rec_scores")
    boxes = item.get("rec_boxes")
    if boxes is None:
        boxes = item.get("rec_polys")
    if boxes is None:
        boxes = item.get("dt_polys")
    if not texts or not scores:
        return None
    return texts, scores, boxes


def _build_lines(extracted, allowlist: str | None) -> list[ProviderLineResult]:
    texts, scores, boxes = extracted
    lines: list[ProviderLineResult] = []
    for index, text in enumerate(texts):
        normalized_text = str(text)
        if allowlist:
            normalized_text = "".join(char for char in normalized_text if char in allowlist)
            if not normalized_text:
                continue
        confidence = float(scores[index]) if index < len(scores) else 0.0
        bounds = _points_to_bounds(boxes[index]) if boxes is not None and index < len(boxes) else None
        lines.append(
            ProviderLineResult(
                text=normalized_text,
                confidence=confidence,
                bounds=bounds,
            )
        )
    return lines


def _to_engine_input(image):
    if hasattr(image, "convert"):
        import numpy as np

        return np.array(image.convert("RGB"))
    return image


def _points_to_bounds(points) -> tuple[int, int, int, int] | None:
    if hasattr(points, "tolist"):
        points = points.tolist()
    if points is None or len(points) == 0:
        return None
    if points and isinstance(points[0], (int, float)):
        if len(points) != 4:
            return None
        return int(points[0]), int(points[1]), int(points[2]), int(points[3])
    xs = [int(point[0]) for point in points]
    ys = [int(point[1]) for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def _line_sort_key(line: ProviderLineResult) -> tuple[int, int]:
    if line.bounds is None:
        return (10**9, 10**9)
    left, top, _, _ = line.bounds
    return (top, left)
