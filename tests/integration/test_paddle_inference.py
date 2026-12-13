import json
import os
import subprocess
import sysconfig
from pathlib import Path

import pytest

from duh_runtime import execute

pytestmark = pytest.mark.paddle


def test_mixed_cli(tmp_path):
    from fixtures.make_pdf import pdf

    source = tmp_path / "mixed.pdf"
    source.write_bytes(pdf("First", None, "Last"))
    proc = subprocess.run(
        [
            Path(sysconfig.get_path("scripts")) / "duh",
            "workflow",
            "anything-to-markdown",
            "--input",
            source,
            "--output",
            tmp_path,
            "--ocr-provider",
            "paddleocr",
            "--language",
            "chi_sim+eng",
            "--json",
        ],
        capture_output=True,
        timeout=180,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result["metrics"]["ocr_pages"] == 1
    directory = tmp_path / result["provenance"]["run_id"]
    text = (
        (directory / (result["data"]["id"] + ".md")).read_text(encoding="utf-8").upper()
    )
    assert text.count("ORANGE") == 1 and text.index("FIRST") < text.index(
        "ORANGE"
    ) < text.index("LAST")
    doc = json.loads(
        (directory / (result["artifacts"][1]["id"] + ".json")).read_bytes()
    )
    (ocr,) = [
        step for step in doc["metadata"]["steps"] if step["tool_id"] == "image.ocr"
    ]
    assert ocr["provider"] == "paddleocr" and "PP-OCRv5" in ocr["provider_version"]


def test_bilingual_offline(tmp_path, monkeypatch):
    import socket

    from PIL import Image, ImageDraw, ImageFont

    attempts = []

    def deny(*args, **kwargs):
        attempts.append(True)
        raise OSError("Network disabled")

    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    font = os.environ.get("DUH_TEST_CJK_FONT")
    if not font:
        pytest.skip("Set DUH_TEST_CJK_FONT to a Chinese TrueType font.")
    image = Image.new("RGB", (960, 180), "white")
    ImageDraw.Draw(image).text(
        (40, 32),
        "中文识别测试 OCR 2026",
        font=ImageFont.truetype(font, 64),
        fill="black",
    )
    path = tmp_path / "chinese.png"
    image.save(path)
    result = execute(
        "image.ocr",
        path.read_bytes(),
        tmp_path,
        provider="paddleocr",
        options={"language": "chi_sim+eng"},
    )
    text = "".join(region.text for region in result.data.regions).replace(" ", "")
    assert "中文" in text and "2026" in text
    assert all(region.confidence is not None for region in result.data.regions)
    assert not attempts
