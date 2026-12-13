from importlib.metadata import PackageNotFoundError

import pytest

from duh_contracts import ToolFailure
from duh_runtime import registry
from duh_tools import paddle_models, paddle_ocr


def test_paddle_registration():
    assert "paddleocr" in registry.describe("image.ocr")["providers"]


def test_missing_packages(monkeypatch):
    def missing(name):
        raise PackageNotFoundError(name)

    monkeypatch.setattr(paddle_ocr, "version", missing)
    status = paddle_ocr.PaddleOCRProvider().check()
    assert not status.available and "extra" in status.reason


def test_missing_models_offline(tmp_path, monkeypatch):
    monkeypatch.setenv("DUH_PADDLE_MODELS", str(tmp_path))
    monkeypatch.setattr(paddle_ocr, "version", lambda _: "test")
    monkeypatch.setattr(
        paddle_models, "urlopen", lambda *a, **kw: pytest.fail("Unexpected download")
    )
    status = paddle_ocr.PaddleOCRProvider().check()
    assert not status.available and "DUH_PADDLE_MODELS" in status.reason
    assert not list(tmp_path.iterdir())


def test_bad_checksum(tmp_path):
    model = tmp_path / "PP-OCRv5_mobile_det"
    model.mkdir()
    damaged = model / "inference.json"
    damaged.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        paddle_models.verify_models(tmp_path, download=True)
    assert damaged.read_bytes() == b"corrupt"


def test_lines():
    page = {
        "rec_texts": ["中文 OCR", "Second"],
        "rec_scores": [0.92, None],
        "rec_boxes": [[0, 2, 70, 30], [2, 34, 56, 60]],
    }
    first, second = paddle_ocr._regions(page)
    assert first.bbox == (0, 2, 70, 30) and first.line == 1
    assert first.text == "中文 OCR" and first.confidence == 0.92
    assert second.line == 2 and second.confidence is None
    page["rec_scores"] = []
    with pytest.raises(ValueError):
        paddle_ocr._regions(page)


def test_paddle_missing_runtime(monkeypatch):
    def fail(_):
        raise ImportError("private path")

    monkeypatch.setattr(paddle_ocr, "_load", fail)
    with pytest.raises(ToolFailure) as error:
        paddle_ocr.PaddleOCRProvider().recognize(b"", "eng")
    assert error.value.error.code == "PROVIDER_UNAVAILABLE"
    assert "private" not in str(error.value)
