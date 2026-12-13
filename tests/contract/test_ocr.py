import pytest
from pydantic import ValidationError

from duh_contracts import ToolFailure
from duh_contracts.documents import OCRResult
from duh_runtime import LocalArtifactStore, execute


def test_bounds(tmp_path):
    ref = LocalArtifactStore(tmp_path).put(b"test", "image/png", "image.png")
    with pytest.raises(ValidationError, match="pixel bounds"):
        OCRResult(
            source=ref,
            page=1,
            width=20,
            height=20,
            regions=[{"text": "abc", "line": 1, "bbox": (0, 0, 21, 10)}],
        )


def test_invalid_options(tmp_path):
    with pytest.raises(ToolFailure, match="schema validation"):
        execute("image.ocr", b"data", tmp_path, options={"language": "../../bad"})
