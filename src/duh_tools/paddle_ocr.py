"""Lazy, local PP-OCRv5 mobile inference with PaddleOCR 3.x."""

import os
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from threading import Lock
from typing import Any

from duh_contracts import ProviderStatus, ToolFailure
from duh_contracts.documents import Region

from .paddle_models import MODELS, verify_models

_LOCK = Lock()


def _root() -> Path:
    return (
        Path(
            os.environ.get("DUH_PADDLE_MODELS")
            or Path.home() / ".cache" / "duh" / "paddle"
        )
        .expanduser()
        .resolve()
    )


@lru_cache(maxsize=1)
def _load(root: Path) -> Any:
    verify_models(root)
    os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
    from paddleocr import PaddleOCR

    det, rec = MODELS
    return PaddleOCR(
        device="cpu",
        cpu_threads=4,
        enable_mkldnn=False,
        text_detection_model_name=det,
        text_detection_model_dir=str(root / det),
        text_recognition_model_name=rec,
        text_recognition_model_dir=str(root / rec),
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )


def _regions(page: dict[str, Any]) -> list[Region]:
    rows = zip(page["rec_texts"], page["rec_scores"], page["rec_boxes"], strict=True)
    return [
        Region(
            text=text.strip(),
            line=i,
            bbox=tuple(int(n) for n in box),
            confidence=float(score) if score is not None else None,
        )
        for i, (text, score, box) in enumerate(rows, 1)
        if text.strip()
    ]


class PaddleOCRProvider:
    id = "paddleocr"

    def check(self) -> ProviderStatus:
        try:
            engine = version("paddleocr")
            runtime = version("paddlepaddle")
            version("opencv-contrib-python")
        except PackageNotFoundError:
            return ProviderStatus(available=False, reason="Install the paddle extra.")
        try:
            verify_models(_root())
        except (ValueError, OSError):
            return ProviderStatus(
                available=False,
                reason="Missing or invalid PP-OCRv5 mobile files. Verify DUH_PADDLE_MODELS.",
            )
        revisions = "/".join(rev[:12] for rev, _ in MODELS.values())
        return ProviderStatus(
            available=True,
            version=f"PaddleOCR {engine}, PaddlePaddle {runtime}, PP-OCRv5 mobile {revisions}",
            languages=["eng", "chi_sim", "chi_tra"],
        )

    def recognize(self, png: bytes, language: str) -> list[Region]:
        # A single multilingual recognizer handles all advertised language hints.
        with _LOCK:
            try:
                import cv2
                import numpy as np

                engine = _load(_root())
            except (
                ImportError,
                OSError,
                RuntimeError,
                TypeError,
                ValueError,
                KeyError,
            ):
                raise ToolFailure(
                    "PROVIDER_UNAVAILABLE",
                    "Cannot initialize PaddleOCR. Check native libraries and local models.",
                ) from None
            try:
                image = cv2.imdecode(
                    np.frombuffer(png, dtype=np.uint8), cv2.IMREAD_COLOR
                )
                (page,) = engine.predict(image)
                return _regions(page)
            except (
                cv2.error,
                RuntimeError,
                ValueError,
                TypeError,
                KeyError,
                IndexError,
                AttributeError,
            ):
                raise ToolFailure(
                    "OCR_FAILED", "PaddleOCR inference or result validation failed."
                ) from None
