import json
import subprocess
import sysconfig
from pathlib import Path

import pytest

pytest.importorskip("pypdfium2")
pytest.importorskip("PIL")

from fixtures.make_pdf import pdf, scan

from duh_contracts import ToolFailure
from duh_runtime import LocalArtifactStore, execute
from duh_workflows import anything_to_markdown


def markdown(result, folder):
    store = LocalArtifactStore(folder / result.provenance.run_id)
    return store.read(result.data).decode()


def test_digital_cli(tmp_path):
    source = tmp_path / "test.pdf"
    source.write_bytes(pdf("First page", "Last page"))
    proc = subprocess.run(
        [
            Path(sysconfig.get_path("scripts")) / "duh",
            "workflow",
            "anything-to-markdown",
            "--input",
            source,
            "--output",
            tmp_path,
            "--json",
        ],
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["metrics"]["ocr_pages"] == 0
    assert next(tmp_path.glob("*/*.md")).read_bytes() == b"First page\n\nLast page\n"


@pytest.mark.parametrize(
    ("payload", "code"),
    [
        (b"%PDF-1.4\ninvalid", "INVALID_PDF"),
        (pdf("X", encrypted=True), "ENCRYPTED_PDF"),
    ],
)
def test_bad_pdf(payload, code, tmp_path):
    with pytest.raises(ToolFailure) as error:
        anything_to_markdown(payload, tmp_path)
    assert error.value.error.code == code
    assert not list(tmp_path.glob("*/*.md"))


def test_page_selection(tmp_path):
    payload = pdf("First", None)
    parsed = execute("pdf.parse", payload, tmp_path)
    assert parsed.data.metadata["page_count"] == 2
    assert parsed.data.blocks[0].page == 1
    rendered = execute("pdf.render", payload, tmp_path, options={"pages": [2]})
    assert [page.page for page in rendered.data.pages] == [2]
    assert next(tmp_path.glob("*/*.png")).read_bytes().startswith(b"\x89PNG")
    with pytest.raises(ToolFailure, match="page numbers"):
        execute("pdf.render", payload, tmp_path, options={"pages": [3]})


def test_mixed_routing(monkeypatch, tmp_path):
    from duh_tools import tesseract

    monkeypatch.setattr(tesseract, "_query", lambda option: ["test", "eng"])

    def recognize(png, language, psm):
        assert png.startswith(b"\x89PNG") and language == "eng" and psm == 6
        return b"level\tpage_num\n5\t1\t1\t1\t1\t1\t10\t20\t50\t30\t95\tMiddle\n"

    monkeypatch.setattr(tesseract, "_recognize", recognize)
    result = anything_to_markdown(pdf("First", "X", "Last"), tmp_path, min_text_chars=2)
    assert markdown(result, tmp_path) == "First\n\nMiddle\n\nLast\n"
    assert result.metrics["ocr_pages"] == 1
    store = LocalArtifactStore(tmp_path / result.provenance.run_id)
    doc = json.loads(store.read(result.artifacts[1]))
    assert doc["metadata"]["ocr_pages"] == [2]
    assert [s["provider"] for s in doc["metadata"]["steps"]] == [
        "pdfium",
        "pdfium",
        "tesseract",
        "builtin",
        "builtin",
    ]
    assert [b["page"] for b in doc["blocks"]] == [1, 2, 3]


def test_invalid_image(tmp_path):
    with pytest.raises(ToolFailure) as error:
        execute("image.ocr", b"not an image", tmp_path)
    assert error.value.error.code == "INVALID_IMAGE"


def test_timeout(monkeypatch, tmp_path):
    monkeypatch.setattr("duh_tools.tesseract._query", lambda option: ["test", "eng"])

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("tesseract", 60)

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(ToolFailure) as error:
        anything_to_markdown(pdf(None), tmp_path)
    assert error.value.error.code == "TIMEOUT"


def test_missing_provider(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", "")
    with pytest.raises(ToolFailure) as error:
        anything_to_markdown(pdf(None), tmp_path)
    assert error.value.error.code == "PROVIDER_UNAVAILABLE"


@pytest.mark.provider
def test_real_ocr(tmp_path):
    path = tmp_path / "sample.png"
    scan().save(path)
    result = execute("image.ocr", path.read_bytes(), tmp_path)
    assert any(
        "ORANGE" in r.text and r.confidence is not None for r in result.data.regions
    )
    doc = execute("ocr.to_document", result.data.model_dump_json().encode(), tmp_path)
    assert "ORANGE" in doc.data.blocks[0].text
    for payload in (path.read_bytes(), pdf(None)):
        assert "ORANGE" in markdown(anything_to_markdown(payload, tmp_path), tmp_path)
    mixed = anything_to_markdown(pdf("First", None, "Last"), tmp_path)
    text = markdown(mixed, tmp_path)
    assert text.count("ORANGE") == 1
    assert text.index("First") < text.index("ORANGE") < text.index("Last")
    assert mixed.metrics["ocr_pages"] == 1
